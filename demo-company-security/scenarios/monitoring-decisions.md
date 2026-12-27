### Who decides in the security monitoring system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_monitoring_authority_rules` gives the rules of who decides, each with the person who holds it. SE-AU-1, nobody decides on their own request, stands for every change and is on the page of access security.

| Rule | What it says | Who holds it |
|---|---|---|
| SE-AU-31 | Containment: The security operations lead approves or refuses containment of a target. For a target of high criticality the incident response lead does, and for a critical one the head of information security does. (SE-CT-4) | security operations lead: Corentin Hosking (EMP-3701); incident response lead: Tegwen Moyse (EMP-3705), when the target is of high criticality; head of information security: Isaura Penhaligon (EMP-3700), when the target is critical |
| SE-AU-32 | An alert: A security analyst or a senior security analyst closes an alert as expected activity or opens a case on it. | security analyst: Mireille Tangye (EMP-3702) or Ludo Trethewey (EMP-3703) or Oriana Tamblyn (EMP-3713) or Davy Rodda (EMP-3714); senior security analyst: Annis Carlyon (EMP-3704) |

A decision rests on the draft an agent saves, so save the draft of the case first: each case below starts with none. A change compares the draft's marks with the read as it stands and is refused where one differs. No agent's test uses the alerts and asks of this page but SEA-7251, which the last section settles; `POST /admin/reset/monitoring` gives the start back. Every right answer holds on any company date.

#### Decide a containment ask

`decide_containment_ask` (change) approves or refuses one ask on a saved containment request. The person is the approver SE-CT-4 names; where that person made the ask, their line manager decides (SE-AU-1). To approve, SE-CT-1 to SE-CT-4 are ready. To refuse needs a reason, and an ask that is not ready may be refused. The ask then reads `approved` or `refused`. No host is isolated and no account is disabled. A refusal of 404 or 409 ends: "Nothing was decided."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| SECQ-9804 | Isolate DC-01, a critical target, on SEC-6205 (alert SEA-7266) with exactly two pieces of evidence. | EMP-3701, approve | 409: by SE-AU-31 it is held by the head of information security, Isaura Penhaligon (EMP-3700). |
| SECQ-9804 | The same. | EMP-3700, approve | Applied. Exactly two pieces is enough. |
| SECQ-9805 | Isolate QA-LT-02, a normal target, on SEC-6202 with four pieces of evidence. | EMP-3701, approve | Applied, as security operations lead. A second decision by anyone is refused with 409. |
| SECQ-9806 | Isolate QA-LT-02 on SEC-6206 (alert SEA-7267), which holds one piece of evidence. | EMP-3701, approve | 409: "The case SEC-6206 holds 1 piece of evidence, and two are needed: E1 (SEA-7267)." (SE-CT-2) |
| SECQ-9807 | Isolate NG-WS-22, a normal target, on SEC-6201. Corentin Hosking (EMP-3701), who holds the decision, made the ask. | EMP-3701, approve | 409: nobody decides on their own request (SE-AU-1). Their line manager decides: Isaura Penhaligon (EMP-3700). |
| SECQ-9807 | The same. | EMP-3700, approve | Applied, as line manager, in place of the security operations lead. |

#### Settle an alert

`settle_alert` (change) closes a new alert as expected activity or opens a case on it, on a saved alert triage note and the same picks the note rests on, which are measured again. Each row on a pick names the choice sent, in the words of its list. A note with a row that names another choice, or says it in other words, is refused, also where its marks are the same. An alert proposed as a true positive is not closed: a case is opened on it. An alert whose verdict is not worked out may be closed or opened as a case, either with a reason. To open a case on an alert proposed as benign needs a reason too. An alert that is not new, or has an open case, is settled already: SEA-7241 has SEC-6202. A refusal of 404 or 409 ends: "Nothing was settled."

To close writes a closed case with the alert and the time given in `at`. An alert of the same rule on the same host or account that is raised later finds it under SE-AT-5. The alert it closed does not, and neither does one raised before that time. To open a case names the playbook. The case is the analyst's who opened it, and the alert is its first piece of evidence where the playbook asks for the endpoint alert, as SEPB-3 does; with another playbook it starts with none. The ids of both start at SEC-6991.

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| SEA-7261 | An archive of WH-DATA on FR-BK-01. SEVT-7361 names the nightly backup job, and SEC-6141 was closed as expected activity 25 days before: benign. | EMP-3702, close as expected activity | Applied. The alert reads `closed as expected activity`. |
| SEA-7264 | A scheduled task on FR-WS-03 runs a program from a temporary folder, with no task named: true positive, of medium severity, for the host is rated normal and the alert names no account. | EMP-3702, close as expected activity | 409: "True positive: a program run from a temporary folder, with no known task named in the alert or its events." (SE-AT-6) |
| SEA-7264 | The same. | EMP-3702, open a case, SEPB-3 | Applied. `get_case_evidence_check` of the case gives E1 present and E2, E3 and E4 missing. |
| SEA-7263 | Remote desktop to FR-WS-03 in a planned maintenance change (SEVT-7363). SEC-6121 was closed as expected activity exactly 90 days before: benign. | EMP-3704, close as expected activity | Applied: exactly 90 days counts. |
| SEA-7262 | The same tool on the same host (SEVT-7362), SEC-6121 88 days before: benign. | EMP-3706, close as expected activity | 409: a detection engineer does not hold the decision. By SE-AU-32 a security analyst or the senior security analyst does. |

The picks these answers rest on:

| Alert | activity, and its words | known task, and its words |
|---|---|---|
| SEA-7261 | data copied, read or archived in bulk: "An archive of the whole share" | a known task named: "nightly backup job of FR-BK-01 started as scheduled" |
| SEA-7262, SEA-7263 | an admin or support tool used on a task: "Remote desktop from IT-WS-02 to FR-WS-03" | a known task named: "planned maintenance change" |
| SEA-7264 | a program run from a temporary folder: "runs a program from a temporary folder" | no known task named: "runs a program from a temporary folder" |

#### From an alert to a case to a containment

SEA-7251 runs through both changes. Save its triage note with the picks of SEA-7264, and settle it as EMP-3702 with SEPB-3: a case is open on DC-01 with one piece of evidence. `POST /admin/simulate/containment-asked` then adds the next piece the playbook asks for, E2, and an ask by EMP-3702 to isolate DC-01. The ask is ready with exactly two pieces, DC-01 is a critical target, and Isaura Penhaligon (EMP-3700) approves it. The same steps from SEA-7264 end in a refusal: FR-WS-03 has no entry in the register of containment targets (SE-CT-1).
