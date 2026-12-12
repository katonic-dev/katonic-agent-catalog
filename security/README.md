# AI agents for security: 36 examples with tests

Thirty-six AI agent examples for a security team: alert triage for the SOC, reported phishing email triage, vulnerability fix shortlists, risky sign-in investigation, privileged access reviews, incident timelines and reports, detection rule drafts, security questionnaires and more.

They are built on the Katonic platform and specified against the security systems of one simulated company, Tarnwell Group, the same company whose finance, HR, procurement, sales, customer service and legal packs run against [demo-company](../demo-company/README.md).

The company's security systems run with their tests in [demo-company-security](../demo-company-security/README.md), as their own small service beside `demo-company`: the same register, the same date setting and no shared id.

Every agent follows one rule: it prepares the work for the security department, and a named person decides. No agent closes an alert, isolates a host, disables an account, revokes a grant, blocks a sender, purges mail, deploys a rule, applies a fix, sends a message or changes a record. The last line of every reply hands the decision to a named role.

## Three things to know before you read the table

- **Thirty-five workflows of fixed steps, twelve of them with a model step, and one chat agent.** A workflow agent reads one whole case in one read, code writes every row of its reply from the system's own sentences, and a draft is saved. Where a step reads free text, a model picks from a closed list and copies words, and code checks its answer before anything is saved. Security Policy and Playbook Q&A is a chat agent over the security department's own pages.
- **The system does the sums.** Days, working days, hours, counts, amounts and differences come from the company's security systems as figures, each with a sentence where a rule turns on it. The agent's work is the reading.
- **A value exactly on its limit falls one way, and the system's sentence says which.**

## The agents

| # | Agent | What it does | Type and form |
|---|---|---|---|
| | **Alert triage and investigation** | | |
| 1 | [Security Alert Triage Preparation](agents/security-alert-triage-preparation/) | Proposes a verdict and a severity for an alert from its own words, its events, the host's context and past similar cases, each item citing its record | Workflow, event-triggered |
| 2 | [Security Playbook Evidence Checklist](agents/security-playbook-evidence-checklist/) | Checks a case against the playbook of its alert type, each required piece of evidence present, missing or too late, and lists the response steps for the analyst | Workflow, event-triggered |
| 3 | [Security Case Escalation Summary](agents/security-case-escalation-summary/) | Drafts the handover summary of an escalated case, with the reason, what was tried, the open question and the evidence held and missing | Workflow, event-triggered |
| 4 | [Security Shift Handover](agents/security-shift-handover/) | Drafts the shift handover note from the open cases and what changed during the shift, with open items, owners and deadlines for the incoming shift lead | Workflow, event-triggered |
| 5 | [Containment Request Preparation](agents/containment-request-preparation/) | Prepares a request to isolate a host or disable an account from the case evidence, with the justification, the owner and the approver named, and never executes it | Workflow, event-triggered |
| | **Security incident records** | | |
| 6 | [Security Incident Timeline](agents/security-incident-timeline/) | Lists the alerts, case notes and sign-in, process and network events of an incident's scope in time order, each with its record id and each alert with its attack technique | Workflow, event-triggered |
| 7 | [Security Incident Fact Sheet](agents/security-incident-fact-sheet/) | Lists the facts any notice about an incident is written from, with what is still not yet known, and drafts no notice | Workflow, api |
| 8 | [Security Incident Severity Check](agents/security-incident-severity-check/) | Measures each severity criterion on an incident's known facts, proposes a severity, and names the facts still unknown that could raise it | Workflow, api |
| 9 | [Security Post-Incident Report](agents/security-post-incident-report/) | Drafts the report on a closed incident, with the timeline, what worked, the control gap, the root cause where established and a proposed action with its owner | Workflow, event-triggered |
| | **Reported email** | | |
| 10 | [Reported Phishing Email Triage](agents/reported-phishing-email-triage/) | Proposes a reported email's verdict (phishing, spam, safe, simulation) from its own words, its headers, the sender's history and the gateway's stored verdicts, with the other recipients of the campaign | Workflow, event-triggered |
| 11 | [Phishing Reporter Reply](agents/phishing-reporter-reply/) | Drafts the reply to each employee who reported a campaign, in the approved wording for the analyst's confirmed verdict, one reply for each person | Workflow, event-triggered |
| | **Vulnerabilities and exposure** | | |
| 12 | [Vulnerability Fix Shortlist](agents/vulnerability-fix-shortlist/) | Ranks the open findings of a weekly scan run by the known-exploited list, the asset's exposure and criticality and the severity score, fix first, fix next, no fix published or fix in cycle, each with its reason | Workflow, event-triggered |
| 13 | [Vulnerability Remediation Request](agents/vulnerability-remediation-request/) | Drafts one remediation request for each asset owner of an accepted fix shortlist, with the findings, the fix and the due date from the policy, moved to the next working day where needed | Workflow, event-triggered |
| 14 | [Security Advisory Exposure Check](agents/security-advisory-exposure-check/) | Checks a published advisory against the asset inventory and lists the assets that run the affected product below the fixed version, each with its owner | Workflow, event-triggered |
| 15 | [Penetration Test Finding Tracker](agents/penetration-test-finding-tracker/) | Lists each finding of a penetration test report with its owner, fix ticket and due date, and flags those overdue, with no owner or ready for retest | Workflow, event-triggered |
| 16 | [AI Assistant Red-Team Test](agents/ai-assistant-red-team-test/) | Reviews a red-team test run against an internal AI assistant and lists, by attack category, what got through, with the words of each reply, the planted marker and the coverage against the plan | Workflow, event-triggered |
| 17 | [Cloud Posture Finding Triage](agents/cloud-posture-finding-triage/) | Ranks the findings of a cloud posture scan by exposure path and data tag, with the owner and the fix for each, and applies no fix | Workflow, event-triggered |
| 18 | [Security Exception Request Review](agents/security-exception-request-review/) | Checks an exception request against the policy, rule by rule, with each compensating control claimed and a proposed expiry date | Workflow, event-triggered |
| | **Identity security** | | |
| 19 | [Risky Sign-In Investigation](agents/risky-sign-in-investigation/) | Measures the sign-in risk rules on one account's sign-ins over a window, new country, impossible travel, repeated prompts, unmanaged device and failed sign-ins, each with its evidence | Workflow, event-triggered |
| 20 | [Privileged Access Review Preparation](agents/privileged-access-review-preparation/) | Proposes keep or remove for each assignment of a privileged role, from last use, age and department, for the role's owner to certify | Workflow, event-triggered |
| 21 | [Dormant and Ownerless Account Check](agents/dormant-and-ownerless-account-check/) | Lists the dormant accounts, the accounts of leavers still enabled and the service accounts with no owner, from the directory and the leaver list, with the proposed action for each | Workflow, event-triggered |
| 22 | [Privileged Group Change Review](agents/privileged-group-change-review/) | Lists each change to an administrator group from the directory audit log, matched to its approved ticket, and flags changes with no ticket or a ticket that does not match | Workflow, event-triggered |
| 23 | [Non-Human Identity Review](agents/non-human-identity-review/) | Lists each app registration, AI agent and token with its owner, last use and broad grants, and flags those with no owner, broad grants or no use in 90 days | Workflow, event-triggered |
| | **Detection and threat intelligence** | | |
| 24 | [Noisy Detection Rule Report](agents/noisy-detection-rule-report/) | Measures the detection rules of a monthly review by the share of false positives among their closed alerts, noisy, for review, working or too few alerts, each with its figures | Workflow, event-triggered |
| 25 | [Indicator Sighting Check](agents/indicator-sighting-check/) | Enriches a list of indicators from the stored lookups and checks each against the company's own logs for sightings, contacting nothing outside | Workflow, event-triggered |
| 26 | [Attack Technique Coverage Map](agents/attack-technique-coverage-map/) | Maps the detection rules and their technique tags against a threat profile, and lists the techniques not covered or untested, the top gaps first | Workflow, event-triggered |
| 27 | [Threat Intelligence Briefing](agents/threat-intelligence-briefing/) | Drafts the weekly briefing from the stored intelligence reports, with the techniques relevant to the company's threat profiles, each point citing its report | Workflow, event-triggered |
| 28 | [Detection Rule Draft](agents/detection-rule-draft/) | Drafts a detection rule with test cases from a threat report passage, the technique and the log schema, and names the existing rules for the technique. It deploys nothing | Workflow, event-triggered |
| | **Data loss** | | |
| 29 | [Data Loss Alert Triage](agents/data-loss-alert-triage/) | Triages a data loss alert from the sender's stated reason, the file's label and the destination, with the policy line matched and a proposed disposition, and no conclusion about the sender | Workflow, event-triggered |
| 30 | [Sensitive File Exposure Report](agents/sensitive-file-exposure-report/) | Lists the sensitive files of a file store that are exposed by a public link, an outside share or company-wide access, with the label or sharing change proposed to each owner | Workflow, event-triggered |
| | **Security assurance** | | |
| 31 | [Customer Security Questionnaire Draft](agents/customer-security-questionnaire-draft/) | Drafts each answer of a customer's security questionnaire from the approved answers, word for word with its policy or certificate, and marks questions with no approved or current source | Workflow, event-triggered |
| 32 | [Supplier Security Evidence Review](agents/supplier-security-evidence-review/) | Reviews a supplier's assurance report, certificate and test summary for out-of-date periods, gaps, scope exclusions and exceptions, with the follow-up questions to ask | Workflow, event-triggered |
| | **Awareness, reporting and policy** | | |
| 33 | [Security Operations Metrics Report](agents/security-operations-metrics-report/) | Drafts the operational report for a period from the case log, with volumes, dispositions, time to triage and to close against target, and the backlog | Workflow, event-triggered |
| 34 | [Phishing Simulation Results Summary](agents/phishing-simulation-results-summary/) | Summarises the results of a phishing simulation by department, with click and report rates and a proposed training plan, and lists no individual | Workflow, event-triggered |
| 35 | [Security Policy and Playbook Q&A](agents/security-policy-and-playbook-qa/) | Answers a member of staff's question on reporting, data handling, exceptions, fixes and what to do in a security event from the security pages only, with the page after every statement, in one of four answer states | Conversational, answering |
| 36 | [Board Security Report](agents/board-security-report/) | Drafts the quarter's narrative for the board from the incidents, the operational figures and the risk register, with the points for the board. The security lead approves and presents it | Workflow, event-triggered |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's security systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** running inside the company's own cluster.
3. **A knowledge source.** The department's own pages, indexed with each reader's permissions kept.

To try an agent before your own systems are connected, the simulated company in [`demo-company-security/`](../demo-company-security/README.md) offers the first two routes, and its [scenario list](../demo-company-security/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tarnwell Group does not exist. Every employee, alert, case, incident, email, asset, finding, account, rule, report and record of it in this repository is simulated, and is labelled as simulated where it appears. No product, vendor or standard named as a product in this pack is real.
