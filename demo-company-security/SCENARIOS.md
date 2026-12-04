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

## Security incident register (system: incidents)

The security incident register: the severity levels an incident is given, each with what it means. Each part an agent reads sits beside these, with its own section below.

### Severity levels

| What | Ids | Notes |
|---|---|---|
| Severity levels | SESV-1 to SESV-4 | SESV-1 Severity 1; SESV-2 Severity 2; SESV-3 Severity 3; SESV-4 Severity 4 |

- `get_severity_level` with `SESV-1` gives Severity 1.
- `get_severity_level` with `SESV-999` answers 404: "No severity level with id SESV-999. The severity levels are SESV-1 to SESV-4."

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

## Access security (system: access)

Access security: the privileged roles of the company's directory, servers and cloud, each with what it covers and its owner. Each part an agent reads sits beside these, with its own section below.

### Privileged roles

| What | Ids | Notes |
|---|---|---|
| Privileged roles | SEPR-1 to SEPR-8 | SEPR-1 Directory administrator; SEPR-2 Server administrator; SEPR-3 Cloud subscription owner; SEPR-4 Mail administrator; SEPR-5 Firewall administrator; SEPR-6 Backup operator; SEPR-7 ERP administrator; SEPR-8 Payroll administrator |

- `get_privileged_role` with `SEPR-1` gives Directory administrator.
- `get_privileged_role` with `SEPR-999` answers 404: "No privileged role with id SEPR-999. The privileged roles are SEPR-1 to SEPR-8."

## Security assurance (system: assurance)

Security assurance: the security policy library, each policy with its owner. Each part an agent reads sits beside these, with its own section below.

### Policies

| What | Ids | Notes |
|---|---|---|
| Policies | SEPL-1 to SEPL-8 | SEPL-1 Information security policy; SEPL-2 Access control standard; SEPL-3 Vulnerability management standard; SEPL-4 Incident response standard; SEPL-5 Data handling standard; SEPL-6 Supplier security standard; SEPL-7 Logging and monitoring standard; SEPL-8 Acceptable use standard |

- `get_policy` with `SEPL-1` gives Information security policy.
- `get_policy` with `SEPL-999` answers 404: "No policy with id SEPL-999. The policies are SEPL-1 to SEPL-8."
