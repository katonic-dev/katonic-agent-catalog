# AI agents for risk and compliance: 36 examples with tests

Thirty-six AI agent examples for a risk and compliance department: internal audit planning, workpapers and reports, control testing and evidence, key risk indicator breaches, regulatory change, third-party due diligence, AI system inventory and risk classification, policy attestations and more.

They are built on the Katonic platform and specified against the risk and compliance systems of one simulated company, Tarnwell Group, the same company whose finance, HR, procurement, sales, customer service and legal packs run against [demo-company](../demo-company/README.md).

The company's risk and compliance systems run with their tests in [demo-company-risk-compliance](../demo-company-risk-compliance/README.md), as their own small service beside `demo-company`: the same register, the same date setting and no shared id.

Every agent follows one rule: it prepares the work for the risk and compliance department, and a named person decides. No agent approves, publishes, rates a risk, passes or fails a control, closes a finding, notifies a regulator, files a register, contacts a reporter or changes a record. The last line of every reply hands the decision to a named role.

## Three things to know before you read the table

- **Thirty-five workflows of fixed steps, fourteen of them with a model step, and one chat agent.** A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved. Where a step reads free text, a model picks from a closed list and copies words, and code checks its answer before anything is saved. Compliance Policy Q&A is a chat agent over the risk and compliance department's own pages.
- **The system does the sums.** Days, working days, hours, counts, amounts and differences come from the company's risk and compliance systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.**

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
| | **Regulatory change and obligations** | | |
| 1 | [Regulatory Publication Triage](agents/regulatory-publication-triage/) | Triages a regulator publication as likely to bear on a business line or set aside, with the paragraph cited, the day in force and whether the register already holds it, for the regulatory change analyst | Workflow, event-triggered |
| 2 | [Obligation Control Mapping](agents/obligation-control-mapping/) | Lists a business line's obligations with no linked control, links to retired obligations and the controls linked to no obligation, with links proposed by shared topic, for the control owners | Workflow, event-triggered |
| | **Policies and attestations** | | |
| 3 | [Policy Attestation Follow-Up](agents/policy-attestation-follow-up/) | Lists who in a manager's team has not attested to a policy campaign, with a reminder drafted for each and the exceptions, for the compliance officer | Workflow, event-triggered |
| 4 | [Compliance Policy Update Draft](agents/compliance-policy-update-draft/) | Drafts the mark-up of a compliance policy after a rule change, tying the change in legal's impact note to the clause it touches and the section of the rule text, for the policy owner to send for approval | Workflow, event-triggered |
| 5 | [Compliance Policy Q&A](agents/compliance-policy-qa/) | Answers a member of staff's question on gifts and hospitality, conflicts of interest, anti-bribery, agents, raising a concern and the code of conduct from the compliance policies only, with the page after every statement, in one of four answer states, as information and not a ruling | Conversational, answering |
| | **Enterprise and operational risk** | | |
| 6 | [Risk Self-Assessment Pre-Read](agents/risk-self-assessment-pre-read/) | Prepares the pre-read of a unit's risk and control self-assessment, one row for each risk with its last rating, what changed since and the register's gaps, for the unit head | Workflow, event-triggered |
| 7 | [Risk Committee Report Preparation](agents/risk-committee-report-preparation/) | Prepares a unit's part of the risk committee paper with a line for each part, every figure checked against the records and the cover paper's counts worked out from them, for the chief risk officer | Workflow, event-triggered |
| 8 | [Key Risk Indicator Breach Review](agents/key-risk-indicator-breach-review/) | Lists each key risk indicator over its threshold with its trend and the linked incidents and open issues, and names the risk owner who states the cause and the action, for the risk manager | Workflow, event-triggered |
| 9 | [Compliance Risk Assessment Preparation](agents/compliance-risk-assessment-preparation/) | Sets the evidence of the year (obligations, incidents, indicator breaches, open findings) beside last year's rating for each compliance risk, for the risk owners, and suggests no rating | Workflow, event-triggered |
| | **Control testing and monitoring** | | |
| 10 | [Control Evidence Request Tracker](agents/control-evidence-request-tracker/) | Prepares the evidence requests of a testing round, one row for each control with the files that have arrived, the items still to arrive and a reminder drafted where an item is overdue, for the control tester | Workflow, event-triggered |
| 11 | [Control Monitoring Exceptions Digest](agents/control-monitoring-exceptions-digest/) | Lists each automated control check that failed, drifted or did not run on the day, with its control, owner and last good result and a ticket drafted for the owner, for the compliance monitoring analyst | Workflow, event-triggered |
| 12 | [Control Test Workpaper Preparation](agents/control-test-workpaper-preparation/) | Prepares a control test workpaper, each attribute filled from the evidence file and words that show it, and marks an attribute with no evidence as a possible exception, for the control tester | Workflow, event-triggered |
| 13 | [Control Evidence Sufficiency Check](agents/control-evidence-sufficiency-check/) | Places each evidence file beside the test step it supports, listing steps with no evidence and files outside the test period or from the wrong system, for the tester, with no pass or fail | Workflow, event-triggered |
| | **Issues, incidents and notifications** | | |
| 14 | [Overdue Remediation Action Digest](agents/overdue-remediation-action-digest/) | Lists a function's remediation actions past due by owner, with a reminder drafted for each and the actions that meet the escalation rule, for the issue manager and the head of function | Workflow, event-triggered |
| 15 | [Issue Remediation Plan Draft](agents/issue-remediation-plan-draft/) | Drafts a remediation plan from the issue's notes and past plans for similar findings, with the evidence that would show it done, naming past plans that did not hold, for the issue owner to date and commit | Workflow, event-triggered |
| 16 | [Incident Notification Readiness Pack](agents/incident-notification-readiness-pack/) | Sets an incident's facts against each notification regime that may apply, with the clock, the facts still missing and the regulator's form filled in, for the compliance officer, and sends nothing | Workflow, event-triggered |
| | **Third-party risk** | | |
| 17 | [Third-Party Intake Pre-Screen](agents/third-party-intake-pre-screen/) | Pre-fills the inherent risk questionnaire of a request for a new third party from the request's own answers, and flags a possible duplicate vendor or service, for the third-party risk analyst | Workflow, event-triggered |
| 18 | [Third-Party Due Diligence Summary](agents/third-party-due-diligence-summary/) | Summarises a third party's due diligence file with each point cited or named as a gap, the entity checked against the vendor master and old documents named, for the third-party risk analyst | Workflow, event-triggered |
| 19 | [Third-Party Reassessment Due List](agents/third-party-reassessment-due-list/) | Lists a relationship owner's third parties due or overdue for reassessment, with the cycle by tier and the incident or contract change that brings each forward, for the third-party risk analyst | Workflow, event-triggered |
| 20 | [Register of Information Preparation](agents/register-of-information-preparation/) | Prepares the draft register of information rows for a batch of ICT contracts, with the data-quality exceptions and the concentration view by provider, for the third-party risk analyst | Workflow, event-triggered |
| | **Conduct and ethics** | | |
| 21 | [Gifts and Conflicts Declaration Review](agents/gifts-and-conflicts-declaration-review/) | Lists the week's gift, hospitality and conflict declarations over threshold, missing approval or naming a bidder in a live tender, for the compliance officer | Workflow, event-triggered |
| 22 | [Ethics Investigation Chronology](agents/ethics-investigation-chronology/) | Prepares a dated chronology and a document index for an ethics case, and lists the allegations with no linked document yet, for the ethics investigator | Workflow, event-triggered |
| 23 | [Speak-Up Report Intake](agents/speak-up-report-intake/) | Drafts the intake summary of a speak-up report with identifiers removed in code, with a category from a fixed list and questions on missing facts, for the ethics and investigations lead, and never identifies the reporter | Workflow, event-triggered |
| | **Internal audit** | | |
| 24 | [Audit Request List Tracker](agents/audit-request-list-tracker/) | Prepares an audit's request list from the prior year's items in scope, with a receipt tracker and chasers drafted for overdue items, for the auditor | Workflow, event-triggered |
| 25 | [Audit Report Preparation](agents/audit-report-preparation/) | Drafts an audit finding's condition, criteria, cause and effect, each citing the workpaper passage it rests on, with the management response, for the chief audit executive | Workflow, event-triggered |
| 26 | [Finding Closure Evidence Pack](agents/finding-closure-evidence-pack/) | Sets the evidence an action owner submitted against each part of the agreed action, naming parts with no evidence or evidence from before the agreement, for the auditor | Workflow, event-triggered |
| 27 | [Audit Sample Selection Proposal](agents/audit-sample-selection-proposal/) | Runs the set rules over every item of an audit test's population, lists the exceptions and proposes the method and count for the rest, for the auditor | Workflow, event-triggered |
| 28 | [Internal Audit Plan Preparation](agents/internal-audit-plan-preparation/) | Sets each area of the audit universe in or out of next year's plan with the reason (cycle, incidents, open findings) and the audit days against those available, for the chief audit executive | Workflow, event-triggered |
| 29 | [Audit Workpaper Review Notes](agents/audit-workpaper-review-notes/) | Drafts review notes on an audit workpaper, naming missing steps, short samples, evidence not on file and conclusions the exceptions do not support, for the reviewer to sign off | Workflow, event-triggered |
| 30 | [Audit Engagement Planning Memo](agents/audit-engagement-planning-memo/) | Drafts an audit planning memo with the scope, the changes since the last audit, the prior work that can be relied on and a preliminary risk and control matrix, for the engagement lead to approve | Workflow, event-triggered |
| | **Privacy and AI governance** | | |
| 31 | [AI System Inventory Record](agents/ai-system-inventory-record/) | Drafts the inventory record of an AI system found with no record, from procurement lines, the cloud agent registry, project documents and survey answers, for the AI governance lead to accept | Workflow, event-triggered |
| 32 | [AI System Risk Classification Preparation](agents/ai-system-risk-classification-preparation/) | Sets each use-case answer of an AI system against the criteria of the simulated AI Act it touches, with the AI management controls already evidenced, for the AI governance committee, and proposes no class | Workflow, event-triggered |
| 33 | [Processing Records Update Check](agents/processing-records-update-check/) | Lists systems holding personal data with no record of processing, records naming retired systems and processors missing from records, for the data protection officer | Workflow, event-triggered |
| 34 | [Data Protection Impact Assessment Preparation](agents/data-protection-impact-assessment-preparation/) | Pre-fills the impact assessment template from a project brief and the vendor's documents, naming special category data, transfers and open questions, for the data protection officer to conclude | Workflow, event-triggered |
| 35 | [AI System Technical File Check](agents/ai-system-technical-file-check/) | Sets each heading a high-risk AI system's technical file needs as present, partial, out of date or missing, with the source document, for the system owner | Workflow, event-triggered |
| 36 | [AI Agent Run Quality Review](agents/ai-agent-run-quality-review/) | Drafts the findings note of a review of five recorded runs of an AI agent in service, each run read against the review points and any failure put to one cause, for the model risk reviewer and the AI system owner | Workflow, event-triggered |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's risk and compliance systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the company's own cluster.
3. **A knowledge source.** The department's own pages, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-company-risk-compliance/`](../demo-company-risk-compliance/README.md) offers the first two routes, and its [scenario list](../demo-company-risk-compliance/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tarnwell Group does not exist. Every employee, regulator, law, obligation, policy, risk, control, test, finding, incident, third party, declaration, audit, AI system and record of it in this repository is simulated, and is labelled as simulated where it appears. No product, vendor or standard named as a product in this pack is real.
