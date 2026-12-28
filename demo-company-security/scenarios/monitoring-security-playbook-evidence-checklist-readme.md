# Note for README.md: Security Playbook Evidence Checklist

Things to know

- `get_case_evidence_check` gives one case whole, checked against its playbook: each piece of evidence missing, too late or present, then each response step as a step for the analyst. Evidence collected exactly at the time limit is in time. A closed case, SEC-6101 and up, has no evidence check, and its answer (404) says so. `save_evidence_checklist` saves a draft for the analyst and changes nothing else. `POST /admin/simulate/case-opened` adds a case from SEC-6901.
