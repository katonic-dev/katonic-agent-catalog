## Table row

| quality | /quality | Incident reports with the incident framework IF-1 to IF-9; audit samples with their documents and the audit standards AS-1 to AS-9; practitioner credentialing files with the privileges register and the privileges rules CP-1 to CP-9; the patient and staff guide GS-1 to GS-40 | 21 |

## Things to know

- One read gives each whole case: `get_incident_review_case`, `get_audit_sample_check`, `get_credentialing_check`. What the system worked out sits under `added_by_the_organisation`, with a standing per row in the words of the marks and `proposal_the_rules_give`. `get_incident_report` (the MCP read), `get_audit_sample` and `get_credentialing_file` give the record as held.
- A value exactly on a limit falls one way: the candour and Board report last dates count; the day 90 days before an incident is inside the window; a longest gap of 12 h 00, an escalation at 60 minutes and a reconciliation at 24 h 00 keep the standard; a percentage exactly on the target meets it; a registration, cover or certificate is in date on its expiry date; the 90th day after the check is within 90 days and the 91st is not; a case count equal to the minimum meets it. Working days leave out Saturdays, Sundays and the holidays of Meridia.
- A preliminary document is not final and proves neither way: the result is unclear. Where two records give different figures, both stand and the percentage is given by each. Where the rules hold nothing (a person who is not a patient, a form signed for the patient by an attorney, a registration with a body of another country), the system says so.
- Audit records are written in full with their patient, as "AUD-9201-3 (PAT-1176)". `list_audit_samples` with `ready_only` gives the samples the monthly clock run starts, and the clock: 30 Nov 2026 is not a first working day; the next run is on 1 Dec 2026.
- The privileges register lists grants by practitioner and code (`list_privileges`); a qualification in a file is recorded as held and never read as a privilege.
- The patient and staff guide is searched by any word (`search_patient_guide`) and read by section (`get_guide_section`). GS-30, GS-31 and GS-33 are built from the revenue rules BL-1, BL-2, BL-3, BL-6, PR-8 and PR-9, so they copy them word for word. The same texts are documents in `healthcare/library/guide/`, written by `tools/make_guide_documents.py`; `tests/test_guide_documents.py` keeps them in step.
- Every save is a draft with earlier versions kept. There is no change operation.
- Arrivals: `incident-reported` (INC-9170 onwards) and `privileges-request` (CRD-9370 onwards), each from four rotating templates.
