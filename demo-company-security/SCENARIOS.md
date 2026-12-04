# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, alert, case, incident, email, asset, finding, account, rule, report and record below.

This page lists every case the simulated company's security systems hold, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [monitoring](#security-monitoring-system-monitoring), [incidents](#security-incident-register-system-incidents), [mail](#mail-protection-system-mail), [exposure](#exposure-management-system-exposure), [access](#access-security-system-access), [assurance](#security-assurance-system-assurance).

## Security monitoring (system: monitoring)

The security monitoring system: the log sources the security team collects, each with its kind and its owner. Each part an agent reads sits beside these, with its own section below.

### Log sources

| What | Ids | Notes |
|---|---|---|
| Log sources | SELS-1 to SELS-6 | SELS-1 Endpoint agent; SELS-2 Directory sign-in log; SELS-3 Mail gateway log; SELS-4 Cloud audit log; SELS-5 Firewall log; SELS-6 Data loss tool |

- `get_log_source` with `SELS-1` gives Endpoint agent.
- `get_log_source` with `SELS-999` answers 404: "No log source with id SELS-999. The log sources are SELS-1 to SELS-6."

### Detection reviews and the noise report

A detection review covers a group of detection rules for one calendar month. For each rule it holds the alerts the queue closed that month as false positives and as true positives, and the alerts still open, which are not judged. Each rule has its owner and the technique it is tagged with. The cases are SEDV-6101 to SEDV-6104. Noisy Detection Rule Report works here.

`get_detection_review_noise` gives the whole case in one call, with one measure for each detection rule under `added_by_the_company`. `get_noise_rules` gives the rules, the closed alerts a rule needs and the shares at which a rule is noisy or for review.

#### Noisy Detection Rule Report

Table heading `Draft noise report. For the detection engineer. No rule changed.`, columns `| # | Detection rule | What the records show | Source | Mark |`, one row for each detection rule. Marks: `noisy`, `for review`, `working`, `too few alerts`. Proposals, the first that applies: `for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review`; `for the detection engineer, look at each rule marked for review`; otherwise `for the detection engineer, no rule needs tuning for the month`. Saved with `save_noise_report` (draft); `list_noise_reports` lists the drafts. The agent's folder is [security/agents/noisy-detection-rule-report](../security/agents/noisy-detection-rule-report/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEDV-6101 | A share exactly on the noisy limit, and a high share on too few alerts. | SEDV-6101 covers seven endpoint rules for the month just gone. SEDR-19 188 of 200 false positives; SEDR-34 40 of 50; SEDR-33 26 of 40; SEDR-16 18 of 19. | SEDR-19 noisy: "SEDR-19 Encoded script command line: 200 alerts closed in October 2026, 188 of them false positives (94 per cent), 80 per cent or more. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: the software deployment tool's own encoded commands. Proposed tuning: leave out commands signed by the software deployment tool. 4 more still open, not counted." SEDR-34 noisy: "SEDR-34 Antivirus found a known tool: 50 alerts closed in October 2026, 40 of them false positives (80 per cent), exactly the 80 per cent at which a rule counts as noisy. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: remote support tools the service desk installs. Proposed tuning: leave out the remote support tools on the approved software list." SEDR-33 for review: "SEDR-33 Office macro starts a script: 40 alerts closed in October 2026, 26 of them false positives (65 per cent), 50 per cent or more and below the 80 per cent at which a rule counts as noisy. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: the finance team's own reporting macros. Proposed tuning: leave out macros from the finance reporting templates. 2 more still open, not counted." SEDR-16 too few alerts: "SEDR-16 New scheduled task runs a script from a temporary folder: 19 alerts closed in October 2026, 18 of them false positives (94.7 per cent). 19 is below the 20 closed alerts a rule needs to be judged. Though 94.7 per cent are false positives, the rule is not judged." To settle first: SEDR-19, SEDR-34. Proposal: `for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review`. |
| SEDV-6102 | A share just below the noisy limit. | SEDV-6102 covers five identity and mail rules. SEDR-11 300 of 320 false positives; SEDR-13 79 of 100; SEDR-21 60 of 100; SEDR-20 8 closed. | SEDR-11 noisy: "SEDR-11 Repeated sign-in failures across accounts: 320 alerts closed in October 2026, 300 of them false positives (93.8 per cent), 80 per cent or more. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: one account locked by an old password on a phone. Proposed tuning: count failures across five or more accounts only. 6 more still open, not counted." SEDR-13 for review: "SEDR-13 Sign-in from a country never seen for the account: 100 alerts closed in October 2026, 79 of them false positives (79 per cent), 50 per cent or more and below the 80 per cent at which a rule counts as noisy. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: staff travelling to the sales offices abroad. Proposed tuning: leave out countries on the approved travel list. 3 more still open, not counted." SEDR-21 for review: "SEDR-21 Link to a newly registered domain clicked: 100 alerts closed in October 2026, 60 of them false positives (60 per cent), 50 per cent or more and below the 80 per cent at which a rule counts as noisy. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: supplier portals registered within the month. Proposed tuning: leave out domains on the supplier register. 1 more still open, not counted." To settle first: SEDR-11. Proposal: `for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review`. |
| SEDV-6103 | Exactly 20 closed alerts, and a share exactly on the review limit. | SEDV-6103 covers four network rules. SEDR-18 45 of 45 false positives; SEDR-14 12 of 20; SEDR-27 30 of 60; SEDR-30 10 of 50. | SEDR-18 noisy: "SEDR-18 Office network host reached the plant network: 45 alerts closed in October 2026, 45 of them false positives (100 per cent), 80 per cent or more. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: the plant's own maintenance laptops. Proposed tuning: leave out the maintenance laptops of plant engineering." SEDR-14 for review: "SEDR-14 Large transfer from a file server to a remote session: 20 alerts closed in October 2026, 12 of them false positives (60 per cent), 50 per cent or more and below the 80 per cent at which a rule counts as noisy. Exactly 20 closed alerts is enough to judge. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: the nightly copy to the backup server. Proposed tuning: leave out transfers to the backup server. 2 more still open, not counted." SEDR-27 for review: "SEDR-27 Remote desktop between workstations: 60 alerts closed in October 2026, 30 of them false positives (50 per cent), exactly the 50 per cent at which a rule is for review. Owner: Pedrek Vingoe (EMP-3706). Most common false positive: the service desk's remote support sessions. Proposed tuning: leave out sessions from the service desk's workstations." To settle first: SEDR-18. Proposal: `for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review`. |
| SEDV-6104 | No rule noisy or for review. | SEDV-6104 covers three cloud and data rules. SEDR-29 8 of 28 false positives; SEDR-25 4 of 22; SEDR-35 3 closed. | No rule is noisy or for review. SEDR-29 working: "SEDR-29 Upload to a personal cloud storage site: 28 alerts closed in October 2026, 8 of them false positives (28.6 per cent), below 50 per cent. 1 more still open, not counted." Proposal: `for the detection engineer, no rule needs tuning for the month`. |

- `get_detection_review_noise` with `SEDV-6199` answers 404: "No detection review with id SEDV-6199. Security monitoring holds no detection review with that id. Nothing else was looked up and nothing was saved."

### Cases and their playbooks

A case holds one alert, its alert type, its analyst and the evidence collected so far, each piece with the playbook's code, its source and the time it was collected. A playbook, one for each alert type, names the evidence a case must hold, the time after the alert by which some pieces must be collected, and the response steps. The cases are SEC-6201 to SEC-6204. Security Playbook Evidence Checklist works here.

`get_case_evidence_check` gives the whole case in one call, with one measure for each piece of evidence or response step under `added_by_the_company`. `list_playbooks` gives the playbooks, their evidence and their response steps.

#### Security Playbook Evidence Checklist

Table heading `Draft evidence checklist. For the analyst. No step taken.`, columns `| # | Evidence or step | What the records show | Source | Mark |`, one row for each piece of evidence or response step. Marks: `missing`, `too late`, `present`, `step for the analyst`. Proposals, the first that applies: `for the analyst, collect each piece of evidence marked missing or too late, then take the response steps`; `for the analyst, collect each piece of evidence marked missing or too late, then take the response steps`; otherwise `for the analyst, take the response steps the playbook names`. Saved with `save_evidence_checklist` (draft); `list_evidence_checklists` lists the drafts. The agent's folder is [security/agents/security-playbook-evidence-checklist](../security/agents/security-playbook-evidence-checklist/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEC-6201 | Evidence collected exactly at the playbook's time limit, and evidence missing. | SEC-6201 holds SEA-7213 under SEPB-3. E1 and E2 on the case; E3 collected at 06:05 for an alert at 02:05; no E4. | E3 present: "E3 A memory image of the host: on the case, memory image of NG-WS-22 attached to the case, collected 29 Nov 2026 at 06:05, 4 hours after the alert at 29 Nov 2026 at 02:05, exactly the 4 hours the playbook SEPB-3 allows, which counts as in time." E4 missing: "E4 The host's owner and its criticality: not on the case. The playbook SEPB-3 requires it." S1 step for the analyst: "S1 Decide with the incident lead whether the host is taken off the network. The playbook SEPB-3 names this step for the analyst; the system takes no step." To settle first: E4. Proposal: `for the analyst, collect each piece of evidence marked missing or too late, then take the response steps`. |
| SEC-6202 | Evidence collected a minute after the playbook's time limit. | SEC-6202 holds SEA-7241 under SEPB-3, alert at 07:42. E3 collected at 11:43; E1, E2 and E4 on the case. | E3 too late: "E3 A memory image of the host: on the case, memory image of QA-LT-02 attached to the case, collected 30 Nov 2026 at 11:43, 4 hours 1 minute after the alert at 30 Nov 2026 at 07:42, beyond the 4 hours the playbook SEPB-3 allows." To settle first: E3. Proposal: `for the analyst, collect each piece of evidence marked missing or too late, then take the response steps`. |
| SEC-6203 | Every piece of evidence present, one with no time limit collected late. | SEC-6203 holds SEA-7202 under SEPB-1. E1 to E4 on the case; E4 collected the day after the alert. | Every piece of evidence the playbook requires is on the case in time. E4 present: "E4 The account holder's answer, asked through a known channel: on the case, answer of the account holder by phone: the sign-in was not theirs, collected 28 Nov 2026 at 14:10. The playbook sets no time for it." Proposal: `for the analyst, take the response steps the playbook names`. |
| SEC-6204 | Two pieces of evidence missing. | SEC-6204 holds SEA-7201 under SEPB-2. E1 and E2 on the case; no E3 or E4. | E3 missing: "E3 Every recipient of the same mail: not on the case. The playbook SEPB-2 requires it." E4 missing: "E4 Sign-ins of the clicking account after the click: not on the case. The playbook SEPB-2 requires it." To settle first: E3, E4. Proposal: `for the analyst, collect each piece of evidence marked missing or too late, then take the response steps`. |

- `get_case_evidence_check` with `SEC-6199` answers 404: "No case with id SEC-6199. Security monitoring holds no case with that id. Nothing else was looked up and nothing was saved."

## Security incident register (system: incidents)

The security incident register: the severity levels an incident is given, each with what it means. Each part an agent reads sits beside these, with its own section below.

### Severity levels

| What | Ids | Notes |
|---|---|---|
| Severity levels | SESV-1 to SESV-4 | SESV-1 Severity 1; SESV-2 Severity 2; SESV-3 Severity 3; SESV-4 Severity 4 |

- `get_severity_level` with `SESV-1` gives Severity 1.
- `get_severity_level` with `SESV-999` answers 404: "No severity level with id SESV-999. The severity levels are SESV-1 to SESV-4."

### Incidents and their timelines

An incident of the security incident register names the hosts and the accounts it is about and a window, from a first minute to a last minute. Its timeline is every alert and event of security monitoring on those hosts or accounts inside the window, and every case note of the incident, in time order. Each alert carries the technique of its detection rule, from the company's technique catalogue, or none where the rule has no tag. The cases are SEIN-7101 to SEIN-7104. Security Incident Timeline works here.

`get_incident_timeline` gives the whole case in one call, with one measure for each entry under `added_by_the_company`. `get_timeline_rules` gives the rules and the minutes within which an entry outside the window is named.

#### Security Incident Timeline

Table heading `Draft incident timeline. For the incident lead. No record changed.`, columns `| # | Entry | What the records show | Source | Mark |`, one row for each entry. Marks: `alert`, `alert with no technique`, `event`, `case note`. Proposals, the first that applies: `for the incident lead, tag a technique on each alert that has none, then accept the timeline as the incident's record`; otherwise `for the incident lead, accept the timeline as the incident's record`. Saved with `save_incident_timeline` (draft); `list_incident_timelines` lists the drafts. The agent's folder is [security/agents/security-incident-timeline](../security/agents/security-incident-timeline/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEIN-7101 | Entries exactly on both limits of the window, and one a minute outside it. | SEIN-7101 names the host AP-LT-04 and the account of EMP-3004, window 08:12 to 10:40. SEVT-7301 and SEA-7201 at 08:12; SEA-7202 to SEA-7204 tagged; SENO-7403 at 10:40; SEVT-7305 at 10:41. | Every alert in the window carries a technique. SEVT-7301 event: "Network event SEVT-7301, 27 Nov 2026 at 08:12, on host AP-LT-04 for the account of Petra Ollerby (EMP-3004), from the firewall log (SELS-5): AP-LT-04 connected to payments-review.example on the web port. It is at the first minute of the window, which is inside it. It shares its minute with SEA-7201: at one minute, events come first, then alerts, then case notes." SEA-7201 alert: "Alert SEA-7201, 27 Nov 2026 at 08:12, on host AP-LT-04 for the account of Petra Ollerby (EMP-3004): A link in a mail opened payments-review.example, a newly registered domain. Raised by SEDR-21 Link to a newly registered domain clicked, tagged SETQ-101 Phishing with a link (getting in). It is at the first minute of the window, which is inside it. It shares its minute with SEVT-7301: at one minute, events come first, then alerts, then case notes." SENO-7403 case note: "Case note SENO-7403, 27 Nov 2026 at 10:40, by Mireille Tangye (EMP-3702): The forwarding rule is removed. Fourteen mails were forwarded between 08:31 and 09:20, and their subjects are listed in the case. It is at the last minute of the window, which is inside it." Proposal: `for the incident lead, accept the timeline as the incident's record`. |
| SEIN-7102 | Alerts whose rules carry no technique. | SEIN-7102 names NG-WS-22, NG-FS-01 and svc-filecopy, window 01:35 to 03:15. SEA-7212 from SEDR-16 and SEA-7213 from SEDR-34, both untagged; SEVT-7310 at 01:31. | SEA-7212 alert with no technique: "Alert SEA-7212, 29 Nov 2026 at 01:52, on host NG-WS-22 for the service account svc-filecopy: A new scheduled task, update-check, runs a script from a temporary folder. Raised by SEDR-16 New scheduled task runs a script from a temporary folder, a rule that carries no technique, so the alert has none. It shares its minute with SEVT-7312: at one minute, events come first, then alerts, then case notes." SEA-7213 alert with no technique: "Alert SEA-7213, 29 Nov 2026 at 02:05, on host NG-WS-22: The antivirus found a known password-reading tool in a temporary folder and quarantined it. Raised by SEDR-34 Antivirus found a known tool, a rule that carries no technique, so the alert has none." To settle first: SEA-7212, SEA-7213. Proposal: `for the incident lead, tag a technique on each alert that has none, then accept the timeline as the incident's record`. |
| SEIN-7103 | An alert at the same minute on a host the incident does not name. | SEIN-7103 names WEB-ORD-01, window 14:00 to 16:45. SEA-7221 and SEA-7222 from SEDR-30; SEA-7229 at 14:03 on LAB-WS-03, not in scope. | Every alert in the window carries a technique. SEA-7221 alert: "Alert SEA-7221, 18 Nov 2026 at 14:03, on host WEB-ORD-01: Requests from 203.0.113.45 with a path traversal pattern against the order portal. Raised by SEDR-30 Exploit pattern against the order portal, tagged SETQ-106 Exploit of an internet-facing application (getting in)." Proposal: `for the incident lead, accept the timeline as the incident's record`. |
| SEIN-7104 | An entry in scope by its account alone. | SEIN-7104 names the service account svc-reporting and no host, window 06:05 to 07:10. SEA-7231 tagged SETQ-119; SEA-7232 from SEDR-35, untagged; SEVT-7333 on RPT-SRV-02. | SEA-7232 alert with no technique: "Alert SEA-7232, 30 Nov 2026 at 06:16, for the service account svc-reporting: The key of svc-reporting read 2,300 files from cloud storage in five minutes. Raised by SEDR-35 Many files read from cloud storage by one key, a rule that carries no technique, so the alert has none." SEVT-7333 event: "Sign-in event SEVT-7333, 30 Nov 2026 at 06:30, on host RPT-SRV-02 for the service account svc-reporting, from the cloud audit log (SELS-4): The report job on RPT-SRV-02 used the key of svc-reporting, as it does each hour. It is in scope by its account; its host RPT-SRV-02 is not named in the incident." To settle first: SEA-7232. Proposal: `for the incident lead, tag a technique on each alert that has none, then accept the timeline as the incident's record`. |

- `get_incident_timeline` with `SEIN-7199` answers 404: "No incident with id SEIN-7199. The security incident register holds no incident with that id. Nothing else was looked up and nothing was saved."

## Mail protection (system: mail)

Mail protection: the mail gateway and the report box, with the approved reply wording for each verdict. Each part an agent reads sits beside these, with its own section below.

### Reply wordings

| What | Ids | Notes |
|---|---|---|
| Reply wordings | SERW-1 to SERW-4 | SERW-1 phishing; SERW-2 spam; SERW-3 safe; SERW-4 simulation |

- `get_reply_wording` with `SERW-1` gives phishing.
- `get_reply_wording` with `SERW-999` answers 404: "No reply wording with id SERW-999. The reply wordings are SERW-1 to SERW-4."

## Exposure management (system: exposure)

Exposure management: the asset inventory, each asset with its product, version, criticality, exposure and owner. Each part an agent reads sits beside these, with its own section below.

### Assets

| What | Ids | Notes |
|---|---|---|
| Assets | SEAS-1 to SEAS-16 | SEAS-1 Remote access gateway; SEAS-2 Customer order portal; SEAS-3 ERP application server; SEAS-4 ERP database server; SEAS-5 Payroll and HR server; SEAS-6 Mail relay; SEAS-7 Northgate file server; SEAS-8 Warehouse scanner hub; SEAS-9 Press line controller; SEAS-10 Backup server; SEAS-11 Company website; SEAS-12 Test laboratory workstation; SEAS-13 Service planning app; SEAS-14 Directory server; SEAS-15 Ferry Row print server; SEAS-16 Sales laptop pool |

- `get_asset` with `SEAS-1` gives Remote access gateway.
- `get_asset` with `SEAS-999` answers 404: "No asset with id SEAS-999. The assets are SEAS-1 to SEAS-16."

### Scan runs and the fix shortlist

A scan run is the weekly vulnerability scan of one group of assets: the assets it covered, the day it ran and the open findings it found, each a vulnerability of the catalogue on one asset of the inventory. The catalogue gives each vulnerability its severity score and its fixed version, or a workaround where none is published, and the known-exploited list is the stored copy of the list of vulnerabilities known to be exploited. The cases are SESR-5101 to SESR-5104. Vulnerability Fix Shortlist works here.

`get_scan_run_ranking` gives the whole case in one call, with one measure for each finding under `added_by_the_company`. `get_fix_ranking_rules` gives the rules and the score at which a score counts as critical.

#### Vulnerability Fix Shortlist

Table heading `Draft fix shortlist. For the vulnerability management lead. No fix applied.`, columns `| # | Finding | What the records show | Source | Mark |`, one row for each finding. Marks: `fix first`, `fix next`, `no fix published`, `fix in cycle`. Proposals, the first that applies: `for the vulnerability management lead, accept the shortlist, the findings marked fix first ahead of all others`; `for the vulnerability management lead, accept the shortlist, the findings marked fix next ahead of the normal cycle`; `for the vulnerability management lead, decide a workaround for each finding with no fix published`; otherwise `for the vulnerability management lead, every finding goes to the normal cycle`. Saved with `save_fix_shortlist` (draft); `list_fix_shortlists` lists the drafts. The agent's folder is [security/agents/vulnerability-fix-shortlist](../security/agents/vulnerability-fix-shortlist/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SESR-5101 | Findings to fix first, and a score just below the critical limit. | SEF-5201 SEVU-4101 (score 9.8, SEKE-31) on SEAS-1 Remote access gateway and SEF-5202 SEVU-4102 (SEKE-32) on SEAS-2 Customer order portal, both internet-facing and critical; SEF-5203 SEVU-4112 (score 8.9) on SEAS-2; SEF-5204 and SEF-5205 low scores. | SEF-5201 fix first: "SEVU-4101 Authentication bypass in the web portal, severity score 9.8, on SEAS-1 Remote access gateway (Corvane VPN 9.2.1) is on the known-exploited list since 12 Nov 2026 (SEKE-31), and the asset faces the internet and is critical. Fix first: upgrade Corvane VPN from 9.2.1 to 9.2.4." SEF-5202 fix first: "SEVU-4102 Path traversal in the static file handler, severity score 7.5, on SEAS-2 Customer order portal (Tessaly web server 2.8.4) is on the known-exploited list since 21 Oct 2026 (SEKE-32), and the asset faces the internet and is critical. Fix first: upgrade Tessaly web server from 2.8.4 to 2.8.7." SEF-5203 fix in cycle: "SEVU-4112 Header injection in the redirect handler, severity score 8.9, on SEAS-2 Customer order portal (Tessaly web server 2.8.4) is not on the known-exploited list, and its score of 8.9 is below the 9.0 at which a score counts as critical. Normal cycle: upgrade Tessaly web server from 2.8.4 to 2.9.0." Proposal: `for the vulnerability management lead, accept the shortlist, the findings marked fix first ahead of all others`. |
| SESR-5102 | A severity score exactly on the critical limit. | SEF-5211 SEVU-4105 (score 9.0) on SEAS-5 Payroll and HR server, of high criticality; SEF-5212 SEVU-4103 (score 8.8) on SEAS-4 ERP database server; SEF-5213 SEVU-4104 (score 5.4). | SEF-5211 fix next: "SEVU-4105 Code execution through the file import, severity score 9.0, on SEAS-5 Payroll and HR server (Quillon HR suite 7.3) is not on the known-exploited list; its score of 9.0 is exactly the 9.0 at which a score counts as critical, on an asset of high criticality. Fix next: upgrade Quillon HR suite from 7.3 to 7.4." SEF-5212 fix in cycle: "SEVU-4103 Privilege escalation through a stored procedure, severity score 8.8, on SEAS-4 ERP database server (Velmora database 12.6) is not on the known-exploited list, and its score of 8.8 is below the 9.0 at which a score counts as critical. Normal cycle: upgrade Velmora database from 12.6 to 12.9." Proposal: `for the vulnerability management lead, accept the shortlist, the findings marked fix next ahead of the normal cycle`. |
| SESR-5103 | A known-exploited finding on an asset that is not exposed, and findings with no fix published. | SEF-5221 SEVU-4107 (SEKE-33) on SEAS-16 Sales laptop pool, medium and not internet-facing; SEF-5222 SEVU-4106 on SEAS-8 and SEF-5223 SEVU-4110 on SEAS-9 with no fixed version; SEF-5224 and SEF-5225 in the normal cycle. | SEF-5221 fix next: "SEVU-4107 Memory corruption in the document preview, severity score 7.8, on SEAS-16 Sales laptop pool (Corvane desktop 23.2) is on the known-exploited list since 21 Nov 2026 (SEKE-33); the asset does not face the internet and its criticality is medium. Fix next: upgrade Corvane desktop from 23.2 to 23.4." SEF-5223 no fix published: "SEVU-4110 Unauthenticated read of the line settings, severity score 8.6, on SEAS-9 Press line controller (Strake line controller 2.0): no fixed version is published. The workaround the catalogue names: block the line settings port at the site firewall." SEF-5222 no fix published: "SEVU-4106 Weak session tokens on the management page, severity score 8.1, on SEAS-8 Warehouse scanner hub (Kellan device hub 4.4): no fixed version is published. The workaround the catalogue names: allow the management page from the IT network only." To settle first: SEF-5223, SEF-5222. Proposal: `for the vulnerability management lead, accept the shortlist, the findings marked fix next ahead of the normal cycle`. |
| SESR-5104 | Every finding in the normal cycle. | SEF-5231 SEVU-4113 (score 4.3) on SEAS-12 Test laboratory workstation, of low criticality. | No finding is to be fixed ahead of the normal cycle. SEF-5231 fix in cycle: "SEVU-4113 Spoofed file names in the download prompt, severity score 4.3, on SEAS-12 Test laboratory workstation (Corvane desktop 23.4) is not on the known-exploited list, and the asset's criticality is low. Normal cycle: upgrade Corvane desktop from 23.4 to 23.6." Proposal: `for the vulnerability management lead, every finding goes to the normal cycle`. |

- `get_scan_run_ranking` with `SESR-5199` answers 404: "No scan run with id SESR-5199. Exposure management holds no scan run with that id. Nothing else was looked up and nothing was saved."

### Accepted shortlists and the remediation requests

An accepted shortlist is the fix shortlist of one scan run as the vulnerability management lead accepted it: the day of acceptance and each finding with its rank. The remediation rules set 7, 14 or 30 days to fix by rank, counted from acceptance, move a due date that is not a working day to the next working day, and give a finding with no fix published a workaround to agree. Each asset has its owner. The cases are SESL-5301 to SESL-5304. Vulnerability Remediation Request works here.

`get_accepted_shortlist_requests` gives the whole case in one call, with one measure for each asset owner under `added_by_the_company`. `get_remediation_rules` gives the rules and the days to fix for each rank.

#### Vulnerability Remediation Request

Table heading `Draft remediation requests. For the vulnerability management lead. No ticket raised.`, columns `| # | Asset owner | What the records show | Source | Mark |`, one row for each asset owner. Marks: `workaround to agree`, `request drafted`. Proposals, the first that applies: `for the vulnerability management lead, agree a workaround with each owner marked workaround to agree, then raise the requests`; otherwise `for the vulnerability management lead, raise the requests as drafted`. Saved with `save_remediation_request_set` (draft); `list_remediation_request_sets` lists the drafts. The agent's folder is [security/agents/vulnerability-remediation-request](../security/agents/vulnerability-remediation-request/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SESL-5301 | A due date that moves to the next working day. | SESL-5301 accepts SESR-5101 on the day before the company date. SEF-5201, SEF-5204 and SEF-5205 belong to EMP-3018; SEF-5202 and SEF-5203 to EMP-3039. | Every finding has a fix and a due date. EMP-3018 request drafted: "Request to Kit Sandercock (EMP-3018), owner of SEAS-1 and SEAS-6: SEF-5201 on SEAS-1 Remote access gateway, Authentication bypass in the web portal (SEVU-4101): fix first, upgrade Corvane VPN from 9.2.1 to 9.2.4, due 7 Dec 2026: 7 days after acceptance is 6 Dec 2026, not a working day, so it moves to the next working day; SEF-5204 on SEAS-6 Mail relay, Information disclosure on the status page (SEVU-4108): fix in cycle, upgrade Ostrel mail relay from 5.0.2 to 5.0.3, due 29 Dec 2026, 30 days after acceptance; SEF-5205 on SEAS-1 Remote access gateway, Weak cipher allowed on the tunnel (SEVU-4111): fix in cycle, upgrade Corvane VPN from 9.2.1 to 9.3, due 29 Dec 2026, 30 days after acceptance." Proposal: `for the vulnerability management lead, raise the requests as drafted`. |
| SESL-5302 | One owner with findings on two assets. | SESL-5302 accepts SESR-5102 two days before the company date. SEF-5211 belongs to EMP-3014; SEF-5212 and SEF-5213 to EMP-3002. | Every finding has a fix and a due date. EMP-3014 request drafted: "Request to Ines Wakefold (EMP-3014), owner of SEAS-5: SEF-5211 on SEAS-5 Payroll and HR server, Code execution through the file import (SEVU-4105): fix next, upgrade Quillon HR suite from 7.3 to 7.4, due 14 Dec 2026: 14 days after acceptance is 12 Dec 2026, not a working day, so it moves to the next working day." EMP-3002 request drafted: "Request to Maren Throssell (EMP-3002), owner of SEAS-3 and SEAS-4: SEF-5212 on SEAS-4 ERP database server, Privilege escalation through a stored procedure (SEVU-4103): fix in cycle, upgrade Velmora database from 12.6 to 12.9, due 28 Dec 2026, 30 days after acceptance; SEF-5213 on SEAS-3 ERP application server, Cross-site scripting in the report viewer (SEVU-4104): fix in cycle, upgrade Merrow ERP from 14.1 to 14.2, due 28 Dec 2026, 30 days after acceptance." Proposal: `for the vulnerability management lead, raise the requests as drafted`. |
| SESL-5303 | Findings with no fix published, and a due date that does not move. | SESL-5303 accepts SESR-5103 on the company date. SEF-5222 (EMP-3033) and SEF-5223 (EMP-3024) have no fix published; SEF-5221 and SEF-5225 belong to EMP-3039; SEF-5224 to EMP-3135. | EMP-3024 workaround to agree: "Request to Leopold Harnett (EMP-3024), owner of SEAS-9: SEF-5223 on SEAS-9 Press line controller, Unauthenticated read of the line settings (SEVU-4110): no fix published, no due date; the catalogue's workaround is to block the line settings port at the site firewall, to agree with the vulnerability management lead." EMP-3033 workaround to agree: "Request to Fergus Wainhouse (EMP-3033), owner of SEAS-8: SEF-5222 on SEAS-8 Warehouse scanner hub, Weak session tokens on the management page (SEVU-4106): no fix published, no due date; the catalogue's workaround is to allow the management page from the IT network only, to agree with the vulnerability management lead." EMP-3039 request drafted: "Request to Saskia Brandreth (EMP-3039), owner of SEAS-16: SEF-5221 on SEAS-16 Sales laptop pool, Memory corruption in the document preview (SEVU-4107): fix next, upgrade Corvane desktop from 23.2 to 23.4, due 14 Dec 2026, 14 days after acceptance; SEF-5225 on SEAS-16 Sales laptop pool, Spoofed file names in the download prompt (SEVU-4113): fix in cycle, upgrade Corvane desktop from 23.2 to 23.6, due 30 Dec 2026, 30 days after acceptance." To settle first: EMP-3024, EMP-3033. Proposal: `for the vulnerability management lead, agree a workaround with each owner marked workaround to agree, then raise the requests`. |
| SESL-5304 | One owner, every finding with a fix. | SESL-5304 accepts SESR-5104 on the company date. SEF-5231 belongs to EMP-3028. | Every finding has a fix and a due date. EMP-3028 request drafted: "Request to Sorrel Haverly (EMP-3028), owner of SEAS-12: SEF-5231 on SEAS-12 Test laboratory workstation, Spoofed file names in the download prompt (SEVU-4113): fix in cycle, upgrade Corvane desktop from 23.4 to 23.6, due 30 Dec 2026, 30 days after acceptance." Proposal: `for the vulnerability management lead, raise the requests as drafted`. |

- `get_accepted_shortlist_requests` with `SESL-5199` answers 404: "No accepted shortlist with id SESL-5199. Exposure management holds no accepted shortlist with that id. Nothing else was looked up and nothing was saved."

## Access security (system: access)

Access security: the privileged roles of the company's directory, servers and cloud, each with what it covers and its owner. Each part an agent reads sits beside these, with its own section below.

### Privileged roles

| What | Ids | Notes |
|---|---|---|
| Privileged roles | SEPR-1 to SEPR-8 | SEPR-1 Directory administrator; SEPR-2 Server administrator; SEPR-3 Cloud subscription owner; SEPR-4 Mail administrator; SEPR-5 Firewall administrator; SEPR-6 Backup operator; SEPR-7 ERP administrator; SEPR-8 Payroll administrator |

- `get_privileged_role` with `SEPR-1` gives Directory administrator.
- `get_privileged_role` with `SEPR-999` answers 404: "No privileged role with id SEPR-999. The privileged roles are SEPR-1 to SEPR-8."

### Accounts, sign-ins and their investigations

A sign-in is one line of the directory's sign-in log for an account: its minute, its result, the address, the place the directory locates it in and the device, managed by the company or not. Each account holds the countries it was seen in and when. A risky sign-in investigation covers one account over a window. The cases are SERI-8201 to SERI-8204. Risky Sign-In Investigation works here.

`get_sign_in_investigation_risk` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_sign_in_risk_rules` gives the rules and their limits.

#### The sign-in risk rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| SE-RS-1 | New country: A successful sign-in from a country the account was not seen in during the 90 days before the window is a risk. | None. |
| SE-RS-2 | Impossible travel: Two successful sign-ins in a row whose places are further apart than 900 km for each hour between them are a risk. Exactly 900 km an hour is not. | Exactly 900 km an hour is not a risk; faster is. |
| SE-RS-3 | Repeated multi-factor prompts: Three or more denied multi-factor prompts in the 10 minutes before an approved one are a risk. Exactly three counts. | Exactly three denied prompts in the 10 minutes before an approved one is a risk. |
| SE-RS-4 | Unmanaged device: A successful sign-in from a device the company does not manage is a risk. | None. |
| SE-RS-5 | Many failed sign-ins: Ten or more failed sign-ins within 60 minutes are a risk. Exactly ten counts. | None. |

#### Risky Sign-In Investigation

Table heading `Draft investigation note. For the identity security engineer. About the account. Nothing revoked.`, columns `| # | Risk rule | What the records show | Source | Mark |`, one row for each rule. Marks: `risk found`, `not enough records`, `no risk found`. Proposals, the first that applies: `for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel`; `for the identity security engineer, find the records the investigation lacks before it is closed`; otherwise `for the identity security engineer, close the investigation with no risk found`. Saved with `save_investigation_note` (draft); `list_investigation_notes` lists the drafts. The agent's folder is [security/agents/risky-sign-in-investigation](../security/agents/risky-sign-in-investigation/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SERI-8201 | Travel exactly at the speed limit, and denied prompts exactly at the count. | SERI-8201 covers SEU-8101. SESI-8301 Northgate 07:40 and SESI-8302 Valtessa 09:40, 1800 km apart; SESI-8303 to SESI-8305 denied, SESI-8306 approved at 13:09. | SE-RS-2 no risk found: "SESI-8301 Northgate to SESI-8302 Valtessa: 1800 km in 120 minutes, 900 km an hour, exactly the 900 km an hour that is not a risk. No two sign-ins in a row are further apart than 900 km an hour allows." SE-RS-3 risk found: "3 prompts denied (SESI-8303, SESI-8304 and SESI-8305) in the 10 minutes before SESI-8306 was approved at 28 Nov 2026 at 13:09, exactly the three that count." Proposal: `for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel`. |
| SERI-8202 | Several risks found on one account. | SERI-8202 covers SEU-8102. SESI-8311 Northgate 08:05; SESI-8312 to SESI-8314 denied; SESI-8315 approved and SESI-8316 succeeded from Ilmar at 08:23 on an unknown browser. | SE-RS-1 risk found: "SESI-8316 27 Nov 2026 at 08:23 succeeded from 198.51.100.23 in Ilmar, Ostria, a country the account was not seen in during the 90 days before the window. Countries seen: Meridia." SE-RS-2 risk found: "SESI-8311 Northgate to SESI-8316 Ilmar: 5608 km in 18 minutes, 18693 km an hour, faster than the 900 km an hour a journey allows." SE-RS-3 risk found: "3 prompts denied (SESI-8312, SESI-8313 and SESI-8314) in the 10 minutes before SESI-8315 was approved at 27 Nov 2026 at 08:23, exactly the three that count." SE-RS-4 risk found: "SESI-8316 27 Nov 2026 at 08:23 succeeded from unknown browser, a device the company does not manage." Proposal: `for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel`. |
| SERI-8203 | Many failed sign-ins, and no other rule firing. | SERI-8203 covers SEU-8103. SESI-8320 to SESI-8331 failed from 203.0.113.9 between 02:10 and 02:54; SESI-8340 succeeded at home. | SE-RS-1 no risk found: "Every successful sign-in in the window is from a country the account was seen in during the 90 days before: Meridia." SE-RS-5 risk found: "12 failed sign-ins from 203.0.113.9 between 29 Nov 2026 at 02:10 and 29 Nov 2026 at 02:54, within 60 minutes. No sign-in from that address succeeded." Proposal: `for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel`. |
| SERI-8204 | Not enough records to measure a rule. | SERI-8204 covers SEU-8104. SESI-8341 from 203.0.113.200, not located; SESI-8342 from Ferry Row; Corvania last seen 91 days before. | SE-RS-1 not enough records: "SESI-8341 30 Nov 2026 at 07:15 succeeded from 203.0.113.200, which the directory does not locate, so its country is not known. The other successful sign-ins are from countries seen: Meridia." SE-RS-2 not enough records: "The distance cannot be worked out for SESI-8341 to SESI-8342, as a place is not located." To settle first: SE-RS-1, SE-RS-2. Proposal: `for the identity security engineer, find the records the investigation lacks before it is closed`. |

- `get_sign_in_investigation_risk` with `SERI-8199` answers 404: "No sign-in investigation with id SERI-8199. Access security holds no sign-in investigation with that id. Nothing else was looked up and nothing was saved."

## Security assurance (system: assurance)

Security assurance: the security policy library, each policy with its owner. Each part an agent reads sits beside these, with its own section below.

### Policies

| What | Ids | Notes |
|---|---|---|
| Policies | SEPL-1 to SEPL-8 | SEPL-1 Information security policy; SEPL-2 Access control standard; SEPL-3 Vulnerability management standard; SEPL-4 Incident response standard; SEPL-5 Data handling standard; SEPL-6 Supplier security standard; SEPL-7 Logging and monitoring standard; SEPL-8 Acceptable use standard |

- `get_policy` with `SEPL-1` gives Information security policy.
- `get_policy` with `SEPL-999` answers 404: "No policy with id SEPL-999. The policies are SEPL-1 to SEPL-8."
