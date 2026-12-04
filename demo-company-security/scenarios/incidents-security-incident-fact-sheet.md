### The facts a notice is written from

A notice about an incident is written by other people from a short list of facts, SE-FS-1 to SE-FS-7. The security incident register holds, beside each incident's facts, its notice details: the alert that detected it, the types of data affected and the minute it was contained. A detail not yet known is held as unknown, and a count of 0 is a known fact. The cases are SEIN-7101 to SEIN-7104. Security Incident Fact Sheet works here.

`get_incident_fact_sheet` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_fact_sheet_rules` gives the fact sheet rules.

#### Security Incident Fact Sheet

Table heading `Draft fact sheet. For the incident lead. No notice written.`, columns `| # | Fact | What the records show | Source | Mark |`, one row for each rule. Marks: `not yet known`, `known`. Proposals, the first that applies: `for the incident lead, find out the facts marked not yet known, then confirm the fact sheet`; otherwise `for the incident lead, confirm the fact sheet before any notice is written from it`. Saved with `save_incident_fact_sheet` (draft); `list_incident_fact_sheets` lists the drafts. The agent's folder is [security/agents/security-incident-fact-sheet](../security/agents/security-incident-fact-sheet/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| SEIN-7101 | Counts that are not yet known. | SEIF-7101 and SEND-7101 hold the facts of SEIN-7101; both counts of people are unknown. | SE-FS-1 known: "Detected 27 Nov 2026 at 08:31 by the alert SEA-7204, 16 minutes before the case was opened." SE-FS-5 not yet known: "How many people's data has left the company is not yet known." SE-FS-6 not yet known: "How many people's data is exposed is not yet known." To settle first: SE-FS-5, SE-FS-6. Proposal: `for the incident lead, find out the facts marked not yet known, then confirm the fact sheet`. |
| SEIN-7102 | A count of 0 beside an unknown. | SEIF-7102 holds 0 people's data left and an unknown exposure; SEND-7102 holds no data types. | SE-FS-4 not yet known: "The types of data affected are not yet recorded." SE-FS-5 known: "Data of no person has left the company: the count on record is 0, which is a known fact." SE-FS-6 not yet known: "How many people's data is exposed is not yet known." To settle first: SE-FS-4, SE-FS-6. Proposal: `for the incident lead, find out the facts marked not yet known, then confirm the fact sheet`. |
| SEIN-7103 | Every fact on record. | SEND-7103 names no alert and no data types; SEIF-7103 holds counts of 0. | Every fact a notice is written from is on record. SE-FS-1 known: "Detected 18 Nov 2026 at 14:20, the minute the case was opened: no alert is named as the one that detected it." Proposal: `for the incident lead, confirm the fact sheet before any notice is written from it`. |
| SEIN-7104 | An incident with data that has left the company. | SEIF-7104 holds 100 people's data left; SEND-7104 names SEA-7231. | Every fact a notice is written from is on record. SE-FS-7 known: "Not yet contained: the incident's status is open, and no minute of containment is recorded." Proposal: `for the incident lead, confirm the fact sheet before any notice is written from it`. |

- `get_incident_fact_sheet` with `SEIN-7199` answers 404: "No incident with id SEIN-7199. The incident register holds no incident with that id. Nothing else was looked up and nothing was saved."
