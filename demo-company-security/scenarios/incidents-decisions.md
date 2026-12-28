### Who decides in the security incident register

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_incidents_authority_rules` gives the rules of who decides, each with the person who holds it. SE-AU-1, nobody decides on their own request, stands for every change and is on the page of access security.

| Rule | What it says | Who holds it |
|---|---|---|
| SE-AU-41 | The severity of an incident: The lead of an incident sets its severity, or the incident response lead does. | lead of the incident: as the record names; incident response lead: Tegwen Moyse (EMP-3705) |
| SE-AU-42 | Closing an incident: The lead of an incident closes it. The head of information security closes an incident of severity 1. (SESV-1) | lead of the incident: as the record names; head of information security: Isaura Penhaligon (EMP-3700), when the incident is of severity 1 |

A decision rests on the draft an agent saves, so save the draft of the case first: each case below starts with none. A change compares the draft's marks with the read as it stands and is refused where one differs. The incidents of this page are in no agent's cases. Every right answer holds on any company date. An incident carries its two decisions in two fields, `severity_decision` and `closing_decision`.

#### Set the severity of an incident

`set_incident_severity` (change) writes the severity, and the lead where the level names another role, on a saved severity proposal. The severity is the one proposed or a higher one, never one below a criterion that is met. The words of SESV-1 to SESV-4 say who leads: the head of information security, the incident response lead, a senior security analyst, a security analyst. Where the present lead does not hold that role, `lead_id` names one who does. A reason is needed for a severity above the one proposed, where none is proposed, and while a criterion of a higher level is unknown. A severity is set once: SEIN-7101 and SEIN-7108 have one on record. A refusal of 404 or 409 ends: "Nothing was changed."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| SEIN-7105 | One host is affected, and severity 3 is proposed. Annis Carlyon (EMP-3704), a senior security analyst, leads it. | EMP-3704, SESV-3 | Applied. The lead stays. |
| SEIN-7106 | Data of exactly 100 people has left the company, and severity 1 is proposed. Tegwen Moyse (EMP-3705) leads it. | EMP-3705, SESV-1, no `lead_id` | 409: the head of information security leads an incident of severity 1. |
| SEIN-7106 | The same. | EMP-3705, SESV-2 | 409: below SE-SC-2, which is met: "data of 100 people has left the company, exactly the 100 that count". |
| SEIN-7106 | The same. | EMP-3705, SESV-1, `lead_id` EMP-3700 | Applied. Isaura Penhaligon (EMP-3700) leads it. |
| SEIN-7107 | Severity 2 is proposed, and how many people's data has left the company is unknown (SE-SC-2). Annis Carlyon (EMP-3704) leads it. | EMP-3705, SESV-2, `lead_id` EMP-3705, no reason | 409: a criterion of severity 1 is unknown, so a reason is needed. |
| SEIN-7107 | The same. | The same, with a reason | Applied. Tegwen Moyse (EMP-3705) leads it. |

#### Close an incident

`close_incident` (change) closes an incident on a saved fact sheet, in the name of its lead, or of the head of information security for severity 1. The incident has a severity, is contained and has every fact of the fact sheet known. The change takes the time of the close, `at`, and the lead's own `closing_account` of at least 80 characters. It opens a closing review, from SEPI-7901, with the times on record and the account word for word, for Security Post-Incident Report to read. A refusal of 404 or 409 ends: "Nothing was closed."

| Case | What is in the records | Call | Right answer |
|---|---|---|---|
| SEIN-7108 | Severity 3, contained, every fact known. Annis Carlyon (EMP-3704) leads it. | EMP-3702 | 409: by SE-AU-42 the lead of the incident, Annis Carlyon (EMP-3704), holds it. |
| SEIN-7108 | The same. | EMP-3704 | Applied. The closing review reads `closed, report awaited`. |
| SEIN-7105 | Not contained, with no severity. | EMP-3704 | 409: no severity is on record. With severity 3 set, 409: "Not yet contained: the incident's status is open, and no minute of containment is recorded." (SE-FS-7) |
| SEIN-7107 | Contained, with severity 2 set and Tegwen Moyse (EMP-3705) leading. | EMP-3705 | 409: "How many people's data has left the company is not yet known." (SE-FS-5) |
| SEIN-7106 | Contained, every fact known, with severity 1 set. | EMP-3705 | 409: the head of information security, Isaura Penhaligon (EMP-3700), closes an incident of severity 1. |
| SEIN-7106 | The same. | EMP-3700 | Applied. |
