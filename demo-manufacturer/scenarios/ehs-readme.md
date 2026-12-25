| ehs | /ehs | Environment, health and safety: safety incident reports, witness statements and reports to the regulator | 0 |

Things to know

- One read gives each whole review, `get_incident_review`; `get_safety_incident` (the MCP read) gives the report as held.
- Exactly 24 hours to report is in time; exactly 7 days lost is not reportable; the regulator's report is due up to and on the fifteenth day after the incident.
- Arrival: `safety-incident-reported` (SIR-2170 onwards), from two rotating templates.
- `get_ehs_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-14).
- `record_days_lost` (change) and `record_regulator_report` (change) are made in the name of the safety manager. Days lost are only corrected upward and never beyond the days since the injury; an eighth day makes the injury reportable. A report to the regulator is recorded, not sent.
