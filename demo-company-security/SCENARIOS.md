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
