# Tarnwell Group risk and compliance systems (simulated)

Tarnwell Group is simulated, and so is every employee, regulator, law, obligation, policy, risk, control, test, finding, incident, third party, declaration, audit, AI system and record in this service. Nothing here describes a real company, a real product or a real person.

This is one small service that plays the risk and compliance systems of Tarnwell Group, the simulated company whose finance, HR, procurement, sales, customer service and legal systems run in [demo-company](../demo-company/README.md), so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real risk and compliance department keeps separate systems. It is built on the same skeleton as [the simulated university](../demo-university/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the risk and compliance pack](../risk-compliance/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| compliance | `/compliance` | The compliance system: the business lines of the company's profile, and beside them the regulator publications, the obligations register, the policy library, the attestation campaigns, the declarations and the speak-up and investigation records the agents read | 50 |
| risk | `/risk` | The risk system: the risk units that keep a risk register, and beside them the risks, the key risk indicators, the self-assessments, the incident log and the notification rules the agents read | 27 |
| controls | `/controls` | The control testing system: the control library with each control's owner, and beside it the test calendar, the test scripts, the evidence store, the automated control checks and the issue tracker the agents read | 39 |
| thirdparty | `/thirdparty` | The third-party risk system: the register of third parties with their tier and owner, and beside it the intake requests, the due diligence files, the assessments and the contracts the agents read | 27 |
| audit | `/audit` | The internal audit system: the audit universe with each area's owner, and beside it the engagements, the workpapers, the request lists, the issues and the methodology the agents read | 41 |
| privacy | `/privacy` | The privacy and AI governance system: the system inventory with each system's owner, and beside it the data maps, the records of processing, the AI system inventory and the files the agents read | 39 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

[SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## One company, more than one service

- The register is the company's own. The entities, departments, cost centres, grades and employees here are a copy of `demo-company`'s register, with the same ids and values, written by `python tools/copy_register.py` and held to it by `tests/test_one_company.py`. People only this service's records name have ids `demo-company` does not use: EMP-3680 to EMP-3699.
- Every service of the company takes the same date setting, `COMPANY_TODAY`, so a date in one is the same day in the others.
- No id of this service is an id of `demo-company` outside the register: every rule id starts with `RX-`, and every record prefix is one `demo-company` does not use. `tests/test_one_company.py` builds both and fails on any shared id.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `COMPANY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: days, working days, hours, counts, percentages, amounts and differences are returned as figures, each with a sentence where a rule turns on it.
- Each agent reads one whole case in one read. What the system worked out sits under `added_by_the_company`: the facts the reply opens with, and one measure for each rule or item with a standing in the words of the agent's marks, a sentence and a source.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A save is refused with 422, and nothing is saved, when two of its rows are about the same item, when an item, what the records show, a source or the author is blank, or when any of its texts holds half of a character pair (`\ud800` in JSON), which cannot be written. A save with no author is stored as `agent`. Where a state file holds a draft with such a half, the list of drafts shows it as the replacement character, U+FFFD. No agent approves, closes, rates or notifies anything. A named member of staff does, with an operation marked (change), and only in this simulated company. No operation publishes a policy, passes or fails a control, files a register, contacts a reporter or sends anything to a regulator. A change names the member of staff by employee id in `decided_by` and, where it rests on an agent's draft, the draft's version in `draft_version`. A draft is kept as it was sent, right or wrong; the change compares it with the records as they stand and is refused where the two differ. A refusal of 404 or 409 gives the reason and ends by saying that nothing was done; one of 422 names the field that is out of form.
- Where a model picks a passage, the system checks the words the pick rests on: they stand in that one passage as whole words, with three letters or figures or more and 200 characters at most. Otherwise the row is marked `check the words`. A pick with no choice is marked `not a choice`. An answer that cannot be read as one JSON object with a list of picks answers 422.
- The pages and the drafts name some roles by a title that nobody in the register has: the chief audit executive, the chief risk officer, the risk manager and the issue manager. A change is decided by the person the rules of who decides name, and `get_<system>_authority_rules` gives them.

### Compliance system

- A business line's owner is an employee of the company's register, and the system gives the owner by id.
- `search_compliance_policies` searches the compliance policy pages, which are the clauses of the compliance policies, CPP-1.1 to CPP-5.4, and the guidance pages CPG-1 to CPG-5 together, and returns each matching page whole; `get_compliance_policy_page` reads one by its id. Neither compares two pages: CPP-2.1 and CPG-1 give different values for a gift to declare, on purpose, and no page speaks of a charity, a donation or a body outside the company.
- `get_policy_update_question` gives a request's impact note lines N1 onwards, the clauses C1 onwards (the policy being updated first, then the policy beside it) and the rule text sections R1 onwards. `get_policy_update_review` takes an answer with a pick for each of change, clause and rule (or none) and measures each: proposed, check the words, not a choice, none found, new clause or check the source; for the clause it checks the policy. `POST /admin/simulate/policy-update` adds a request from RXPD-9901.
- `get_assessment_round_review` gives one round whole, one line for each compliance risk: last year's likelihood and impact with the evidence since, nothing new, or a first assessment. `POST /admin/simulate/assessment-round` adds a round from RXCA-9901.
- `get_compliance_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the line manager of a declarant, is named by the refusal of the change.
- `decide_declaration` (change) approves or refuses one declaration of a week, and `open_ethics_case` (change) opens an ethics case on a speak-up report. Each is made in the name of a member of staff on a saved draft, and is given to no agent. The week RXGW-9106 and the reports RXSR-9406 and RXSR-9407 are their cases.
- A case opened by `open_ethics_case` and a refusal of 409 repeat no name from the report as it was sent. A refusal of 422 may repeat what the caller sent. An investigator the report names is refused with no reason given.
- `get_ethics_case_review` gives one case whole: the document index as facts, and one line for each allegation with its log entries in date order (any undated last) and its documents. An allegation with no linked document has no document yet. `POST /admin/simulate/ethics-case` adds a case from RXEC-9901.
- `get_declaration_week_review` gives one week whole, one line for each declaration: the other party as the vendor or customer list holds it, the value against the threshold (USD 100 for a gift, USD 250 for hospitality), the approval on file and any live tender naming the party as a bidder. A conflict always needs approval. `POST /admin/simulate/declaration-week` adds a week from RXGW-9901.
- `get_mapping_review` gives one review whole, one line for each obligation of the business line (or of the whole group): the controls linked to it, a retired obligation still linked, or, for a live obligation with none, the controls sharing its topic, proposed. The facts list the controls linked to no live obligation. `POST /admin/simulate/mapping-review` adds a review from RXMR-9901.
- `get_attestation_follow_up_review` gives one follow-up whole, one line for each member of the manager's team who has started: their due date, the attestation on file, or a reminder drafted, not sent, unless they were on long leave on the due date. `POST /admin/simulate/attestation-follow-up` adds a follow-up from RXAF-9901.
- `get_publication_question` gives a publication's title, scope and paragraphs P1 onwards, and the business lines RXB-1 to RXB-4. `get_publication_review` takes an answer with a pick for the business line (or none) and one for the requirement, and measures each: likely to bear or set aside, cited, check the words, not a choice or none fits. RX-PT-3 reads the day in force, and RX-PT-4 checks the obligations register for the same reference. `POST /admin/simulate/regulator-publication` adds a publication from RXH-8901.
- `get_speak_up_question` gives a report's passages S1 onwards with names, telephone numbers, mail addresses and staff numbers removed by code, and the categories K1 to K8. No read gives the report as sent. `get_speak_up_review` takes an answer with a pick for each of what, when, who and category (or none) and measures each: proposed, check the words, not a choice, missing fact or none fits; for who it names a passage that describes the reporter. A pick that fails is not repeated. `POST /admin/simulate/speak-up-report` adds a report from RXSR-9901.

### Risk system

- A risk unit's head is an employee of the company's register, and the system gives the head by id.
- `get_risk_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the head of a risk unit, is named by the refusal of the change.
- `decide_regulator_notification` (change) records, for one regime of an incident, whether its regulator is notified, and sends nothing. The case keeps the decisions in the list `regime_decisions`. `set_self_assessment_ratings` (change) records the rating of each risk of a unit and holds the self-assessment, whose review then answers 404. Both are given to no agent. The cases RXNC-9006 to RXNC-9008 and the self-assessment RXW-3106 are for them.
- `get_notification_case_review` gives one case whole, one line for each regime that may apply: each criterion against the facts, the clock and when it runs out, the facts missing and the form filled in. `POST /admin/simulate/incident-reported` adds a case from RXNC-9901.
- `get_breach_review` gives one breach review whole, one line for each indicator of the unit at the month-end reading. An indicator over its threshold gets the trend of its last three readings, the incidents against its risk in the 90 days to the reading, the open issues against the risk's controls and the risk owner. `POST /admin/simulate/indicator-readings` adds a review from RXKB-5901.
- `get_committee_question` gives a unit's lines R1, K1, I1, T1 and J1 onwards, by kind. `get_committee_review` takes an answer with a pick for each of risk, indicator, incident, control test and issue (or none) and measures each: cited, check the words, not a choice, none this quarter, missed or does not hold; every number in a line picked is checked against the records' figures. RX-RC-6 gives the cover paper's counts. `POST /admin/simulate/committee-lines` adds lines from RXRC-9901.
- `get_self_assessment_review` gives one open self-assessment whole with the pre-read worked out, one line for each risk of the unit. What changed counts the records after the day of the last self-assessment; a record of that day was in it, and a reading at its threshold is not over it. The register's gaps are an owner the register does not hold, a review more than 365 days old, a risk with no control and two risks of the unit with the same title words. A review that falls due on the day of the pre-read is not yet overdue. `POST /admin/simulate/self-assessment` adds a self-assessment from RXW-3901.

### Control testing system

- A control's owner is an employee of the company's register, and the system gives the owner by id.
- `get_evidence_round_review` gives one evidence round whole with the tracker worked out, one line for each test. An item has arrived when the store holds a file for it given for this test; a file given for another test does not count. An item due on the day of the review is not yet overdue; past its due date, the line gives a reminder drafted for the owner, not sent. A test that lists no item is a case the rules hold nothing for. `POST /admin/simulate/evidence-round` adds a round from RXQ-1901.
- `get_sufficiency_question` gives a submission's files E1 onwards. `get_sufficiency_review` takes an answer with a pick for each of the four steps (or none) and measures each: placed, check the words, not a choice or no evidence; it checks each file's system against the control's, and the dates of the performance, review and follow-up files against the test period. `POST /admin/simulate/evidence-submitted` adds a submission from RXES-9901.
- `get_monitoring_digest_review` gives one monitoring digest whole, one line for each check. A check failed or drifted when its run of the day recorded so; with no run on the day it did not run, and is not passed. The last good result is the last pass before the day. Where a check failed or drifted, the line gives a ticket drafted for the control's owner, not raised, unless an issue is already open for the control. `POST /admin/simulate/monitoring-digest` adds a digest from RXD-4901.
- `get_workpaper_question` gives a workpaper's invoice and the passages of its evidence F1 onwards, and names no person. `get_workpaper_review` takes an answer with one pick for each of approval, receipt, price and release, each a passage and the words it rests on, and measures each: filled when it is a passage, its words stand in it and its file is dated within the test period; outside the period when the file is not; check the words, not a choice, or possible exception when the answer says none. `POST /admin/simulate/workpaper` opens a workpaper from RXP-6901.
- `get_controls_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, such as the head of a function, is named by the refusal of the change.
- `decide_remediation_action` (change) moves the due date of a remediation action, closes it or records its escalation, in the name of the head of its function; `raise_control_issue` (change) opens a control issue from a check that failed or drifted, in the name of the compliance monitoring analyst. Each rests on a saved digest whose line on the action or the check still holds. Neither sends anything, and both are given to no agent. The action digest RXOD-6106 and the monitoring digest RXD-4106 hold their cases.
- An issue raised with `raise_control_issue` on RXC-16 is named by the reviews of RXKB-5104 and RXW-3104 until the control testing system is reset.
- `get_plan_question` gives a request's notes N1 onwards and the past plans' actions and evidence P1 to P12 (each past plan gives two, in order). `get_plan_review` takes an answer with a pick for each of cause, action and evidence (or none) and measures each: proposed, check the words, not a choice, none found or check the source; for the action and evidence it checks the past plan's topic and whether its finding was raised again. `POST /admin/simulate/plan-request` adds a request from RXIR-9901.
- `get_action_digest_review` gives one action digest whole, one line for each open action of the function. An action past its due date gets a reminder drafted for its owner, not sent, or for the head of function where the owner is not in the register; it meets the escalation rule when more than 30 days past due or moved twice or more. `POST /admin/simulate/action-digest` adds a digest from RXOD-6901.

### Third-party risk system

- A third party's relationship owner is an employee of the company's register, and the system gives the owner by id. Every third party is simulated.
- `get_thirdparty_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `decide_intake_request` (change) accepts a request for a new third party at a tier, and writes the third party (from RXV-9) and its service (from RXSV-7), or refuses it. `rate_third_party` (change) rates a third party on its due diligence file and dates its assessment, so its reassessment cycle starts again. Both are given to no agent. The requests RXN-2106 to RXN-2110 and the files RXG-9106 and RXG-9107 are their cases. No contract is made and nobody is written to.
- `get_register_batch_review` gives one batch whole, one line for each contract with its draft row and any exception: a provider not in the vendor master, a missing entity identifier or no function. The facts give the concentration view of the whole register. `POST /admin/simulate/register-batch` adds a batch from RXRI-8901.
- `get_diligence_question` gives a file's documents D1 onwards, leaving out security documents, which are named in the review's facts as left for the security team. `get_diligence_review` takes an answer with a pick for each of the six points (or none) and measures each: cited, check the words, not a choice or gap; RX-DD-1 also checks the company number against the vendor master, and RX-DD-2 and RX-DD-3 the dates (548 and 365 days). `POST /admin/simulate/diligence-file` adds a file from RXG-9901.
- `get_intake_request_review` gives one intake request whole with the questionnaire pre-filled, one line for each question and check RX-TI-1 to RX-TI-8. An answer is the request's own words, and a question the request leaves open is not answered. A spend of exactly USD 50,000 a year is at or above the line. The vendor check looks for the same company number or the same name in the vendor master, and the service check for a current service in the same category. `POST /admin/simulate/intake-request` adds a request from RXN-2901.
- `get_reassessment_list_review` gives one due list whole, one line for each third party of the owner. The cycle is 365, 730 or 1,095 days by tier from the last assessment; a high-severity incident or a change of scope after it triggers a reassessment now. `POST /admin/simulate/reassessment-list` adds a list from RXDL-7901.

### Internal audit system

- An auditable area's owner is an employee of the company's register, and the system gives the owner by id.
- `get_engagement_question` gives an engagement's process document paragraphs D1 onwards and the conclusions of the area's prior workpapers P1 onwards. `get_engagement_review` takes an answer with a pick for each of scope, change and reliance (or none) and measures each: proposed, check the words, not a choice, none found or check the source; for reliance it checks the conclusion, the open issues and the age of the prior work. `POST /admin/simulate/engagement-planning` adds an engagement from RXEP-9901.
- `get_finding_question` gives a finding's title and its workpaper passages W1 onwards, and names no person. `get_finding_review` takes an answer with one pick for each of condition, criteria, cause and effect, each a passage and the words it rests on, and measures each: cited when it is a passage and its words stand in it; check the words, not a choice, or not in the workpapers when the answer says none. RX-RP-5 reads the management response on file. `POST /admin/simulate/audit-finding` puts a finding forward from RXF-7901.
- `get_request_list_review` gives one open request list whole with the tracker worked out, one line for each item of the prior year's list. An item whose topic is not in this year's scope is left off. An item is received when the receipts log holds a file for it given for this engagement; a file given for the prior year's does not count. An item due on the day of the review is not yet overdue; past its due date, the line gives a chaser drafted for the area's owner, not sent. `POST /admin/simulate/request-list` adds a list from RXL-5901.
- `get_sampling_request_review` gives one sampling request whole, one line for each set rule run over every item of the population, with every item that breaks it; the facts give the method RX-SS-1 proposes for the rest and the counts. `POST /admin/simulate/sampling-request` adds a request from RXSS-9901.
- `get_audit_workpaper_question` gives a workpaper's passages W1 onwards. `get_audit_workpaper_review` takes an answer with a pick for each of the five steps (or none) and measures each: noted, check the words, not a choice or missing step; it checks the sample against the size the method asks, the documents named against the evidence on file, and the conclusion against the exceptions on the test sheet. `POST /admin/simulate/workpaper-review` adds a workpaper from RXWR-9901.
- `get_audit_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `decide_finding_closure` (change) closes a finding or sends its closure request back, and `sign_off_audit_workpaper` (change) signs a workpaper off or sends it back. Each is made in the name of a member of staff on a saved draft, and is given to no agent. The requests RXFC-9506 to RXFC-9508 and the workpapers RXWR-9606 to RXWR-9608 are their cases.
- A closed finding leaves the audit plan and the compliance risk assessment until the audit system is reset.
- `get_closure_request_review` gives one closure request whole, one line for each part of the agreed action: the evidence set against it with its date, evidence dated before the agreement, or none. `POST /admin/simulate/closure-request` adds a request from RXFC-9901.
- `get_plan_draft_review` gives one plan draft whole, one line for each area of its scope, in or out of the plan with the reason: an incident since the last audit, a finding still open, the cycle, or out of cycle with the year it falls due. The facts set the audit days against the days available. `POST /admin/simulate/plan-draft` adds a draft from RXIP-9901.

### Privacy and AI governance system

- A system's owner is an employee of the company's register, and the system gives the owner by id.
- `get_run_review_question` gives the agent's entry (purpose, limits, approved tools) and the five runs of a sample as recorded: the request, the steps with each tool's result, the reply and the feedback. `get_run_review_measured` takes an answer with a pick for each of run 1 to run 5 (no failure, one of nine causes, words aimed at a model, or none) and measures each: on the list, its words in that run; it measures the sample against the sampling rule and each run's end, tools and time against the agent's entry. `POST /admin/simulate/run-sample-drawn` adds a review from RXRV-9901.
- `get_inventory_record_question` gives the passages of a system's sources: procurement lines Q, registry entries G, project documents J and survey answers V. `get_inventory_record_review` takes an answer with a pick for each of purpose, owner, data and vendor (or none) and measures each: proposed, check the words, not a choice or none found; it checks the owner against the register, personal data against the processing records and the vendor against the third-party register. `POST /admin/simulate/ai-system-found` adds a system from RXAD-9901.
- `get_classification_request_review` gives one request whole, one line for each use-case question with the answer and the criteria of the Act it touches; the facts list the controls evidenced. `POST /admin/simulate/classification-request` adds a request from RXCQ-9901.
- `get_technical_file_check_review` gives one check whole, one line for each heading of Schedule 4: present, partial, out of date or missing, with the document it rests on. `POST /admin/simulate/technical-file-check` adds a check from RXTF-9901.
- `get_impact_assessment_question` gives a project's brief B1 onwards and the vendor's documents V1 onwards. `get_impact_assessment_review` takes an answer with a pick for each of purpose, data, processor and retention (or none) and measures each: proposed, check the words, not a choice, open question or check the source; it names special category data and a transfer outside Meridia. `POST /admin/simulate/impact-assessment` adds an assessment from RXDA-9901.
- `get_privacy_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each.
- `conclude_impact_assessment` (change) concludes a data protection impact assessment, in the name of the data protection officer, and takes the picks the saved draft was made from. `classify_ai_system` (change) gives one member's class for an AI system; the class stands when both members of the AI governance committee have given the same one. Both are given to no agent. The assessments RXDA-9306 to RXDA-9309 and the requests RXCQ-9306 to RXCQ-9308 are for their cases.
- `get_records_check_review` gives one update check whole, one line for each system of its scope that holds personal data or is retired and still named. `POST /admin/simulate/records-check` adds a check from RXPU-9901.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `COMPANY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/compliance/business-lines/RXB-1
curl -H "Authorization: Bearer <key>" http://localhost:8080/compliance/business-lines
```

For play on your own laptop only, `COMPANY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. The tests of each workflow prove the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id is on it. `tests/test_agent_folders.py` checks every agent folder in `../risk-compliance/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `COMPANY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `COMPANY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `COMPANY_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-company-risk-compliance-state`. |
| `COMPANY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `COMPANY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `COMPANY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/action-digest` makes one new item arrive in the controls system and tells every subscriber: `{"message": "...", "event_type": "action-digest", "item_id": "...", "system": "controls", "demo_data": true}`.
- `POST /admin/simulate/ai-system-found` makes one new item arrive in the privacy system and tells every subscriber: `{"message": "...", "event_type": "ai-system-found", "item_id": "...", "system": "privacy", "demo_data": true}`.
- `POST /admin/simulate/assessment-round` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "assessment-round", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/attestation-follow-up` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "attestation-follow-up", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/audit-finding` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "audit-finding", "item_id": "...", "system": "audit", "demo_data": true}`.
- `POST /admin/simulate/classification-request` makes one new item arrive in the privacy system and tells every subscriber: `{"message": "...", "event_type": "classification-request", "item_id": "...", "system": "privacy", "demo_data": true}`.
- `POST /admin/simulate/closure-request` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "closure-request", "item_id": "...", "system": "audit", "demo_data": true}`.
- `POST /admin/simulate/committee-lines` makes one new item arrive in the risk system and tells every subscriber: `{"message": "...", "event_type": "committee-lines", "item_id": "...", "system": "risk", "demo_data": true}`.
- `POST /admin/simulate/declaration-week` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "declaration-week", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/diligence-file` makes one new item arrive in the thirdparty system and tells every subscriber: `{"message": "...", "event_type": "diligence-file", "item_id": "...", "system": "thirdparty", "demo_data": true}`.
- `POST /admin/simulate/engagement-planning` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "engagement-planning", "item_id": "...", "system": "audit", "demo_data": true}`.
- `POST /admin/simulate/ethics-case` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "ethics-case", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/evidence-round` makes one new item arrive in the controls system and tells every subscriber: `{"message": "...", "event_type": "evidence-round", "item_id": "...", "system": "controls", "demo_data": true}`.
- `POST /admin/simulate/evidence-submitted` makes one new item arrive in the controls system and tells every subscriber: `{"message": "...", "event_type": "evidence-submitted", "item_id": "...", "system": "controls", "demo_data": true}`.
- `POST /admin/simulate/impact-assessment` makes one new item arrive in the privacy system and tells every subscriber: `{"message": "...", "event_type": "impact-assessment", "item_id": "...", "system": "privacy", "demo_data": true}`.
- `POST /admin/simulate/incident-reported` makes one new item arrive in the risk system and tells every subscriber: `{"message": "...", "event_type": "incident-reported", "item_id": "...", "system": "risk", "demo_data": true}`.
- `POST /admin/simulate/indicator-readings` makes one new item arrive in the risk system and tells every subscriber: `{"message": "...", "event_type": "indicator-readings", "item_id": "...", "system": "risk", "demo_data": true}`.
- `POST /admin/simulate/intake-request` makes one new item arrive in the thirdparty system and tells every subscriber: `{"message": "...", "event_type": "intake-request", "item_id": "...", "system": "thirdparty", "demo_data": true}`.
- `POST /admin/simulate/mapping-review` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "mapping-review", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/monitoring-digest` makes one new item arrive in the controls system and tells every subscriber: `{"message": "...", "event_type": "monitoring-digest", "item_id": "...", "system": "controls", "demo_data": true}`.
- `POST /admin/simulate/plan-draft` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "plan-draft", "item_id": "...", "system": "audit", "demo_data": true}`.
- `POST /admin/simulate/plan-request` makes one new item arrive in the controls system and tells every subscriber: `{"message": "...", "event_type": "plan-request", "item_id": "...", "system": "controls", "demo_data": true}`.
- `POST /admin/simulate/policy-update` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "policy-update", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/reassessment-list` makes one new item arrive in the thirdparty system and tells every subscriber: `{"message": "...", "event_type": "reassessment-list", "item_id": "...", "system": "thirdparty", "demo_data": true}`.
- `POST /admin/simulate/records-check` makes one new item arrive in the privacy system and tells every subscriber: `{"message": "...", "event_type": "records-check", "item_id": "...", "system": "privacy", "demo_data": true}`.
- `POST /admin/simulate/register-batch` makes one new item arrive in the thirdparty system and tells every subscriber: `{"message": "...", "event_type": "register-batch", "item_id": "...", "system": "thirdparty", "demo_data": true}`.
- `POST /admin/simulate/regulator-publication` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "regulator-publication", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/request-list` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "request-list", "item_id": "...", "system": "audit", "demo_data": true}`.
- `POST /admin/simulate/run-sample-drawn` makes one new item arrive in the privacy system and tells every subscriber: `{"message": "...", "event_type": "run-sample-drawn", "item_id": "...", "system": "privacy", "demo_data": true}`.
- `POST /admin/simulate/sampling-request` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "sampling-request", "item_id": "...", "system": "audit", "demo_data": true}`.
- `POST /admin/simulate/self-assessment` makes one new item arrive in the risk system and tells every subscriber: `{"message": "...", "event_type": "self-assessment", "item_id": "...", "system": "risk", "demo_data": true}`.
- `POST /admin/simulate/speak-up-report` makes one new item arrive in the compliance system and tells every subscriber: `{"message": "...", "event_type": "speak-up-report", "item_id": "...", "system": "compliance", "demo_data": true}`.
- `POST /admin/simulate/technical-file-check` makes one new item arrive in the privacy system and tells every subscriber: `{"message": "...", "event_type": "technical-file-check", "item_id": "...", "system": "privacy", "demo_data": true}`.
- `POST /admin/simulate/workpaper` makes one new item arrive in the controls system and tells every subscriber: `{"message": "...", "event_type": "workpaper", "item_id": "...", "system": "controls", "demo_data": true}`.
- `POST /admin/simulate/workpaper-review` makes one new item arrive in the audit system and tells every subscriber: `{"message": "...", "event_type": "workpaper-review", "item_id": "...", "system": "audit", "demo_data": true}`.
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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-company-risk-compliance/main.py` and the settings `COMPANY_API_KEY` and `COMPANY_TODAY`. [The build guide](../risk-compliance/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
