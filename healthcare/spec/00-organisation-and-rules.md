# The organisation and the rules

The healthcare pack is a starter pack: twelve agents and three desks, built against one invented hospital and community health network. This file says who the organisation is, which systems it runs, the rules every system and every agent keeps, and the reply shape the desks read. The area files give each group's agents with their cases and right answers:

- [01-patient-access-and-flow.md](01-patient-access-and-flow.md): group 1, the patient access and flow desk.
- [02-revenue-cycle.md](02-revenue-cycle.md): group 2, the revenue cycle desk.
- [03-quality-and-compliance.md](03-quality-and-compliance.md): group 3, the quality and compliance desk, and the guide questions in chat.
- [04-desks.md](04-desks.md): the three desks.

## The organisation

**Halverne Health** is invented. It runs one acute hospital, Halverne General Hospital, and three community clinics in Port Ilvane, the harbour city of the invented country Meridia, the country of the other packs. It takes referrals, books appointments, keeps waiting lists, admits and discharges patients, asks payers for prior authorisation, sends claims and bills, reports incidents, audits its records and grants clinical privileges. Amounts are in USD. The public holidays of Meridia are those the other demo companies use: Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter Day (16 Nov).

The clinics are Old Harbour Clinic, Saltmarsh Clinic and Northgate Clinic. Patients are covered by one of three invented payers: the Meridia Health Fund (public), Harbourline Health Insurance and Tallowby Mutual Health (private), or pay for themselves.

A web search on 30 Nov 2026 for "Halverne" with hospital, health and clinic found no hospital, company or place of that name.

The organisation's date is pinned: start the service with `HEALTH_TODAY=2026-11-30`. Every date and time in the data is built from it, so the right answers on [SCENARIOS.md](../../demo-health/SCENARIOS.md) hold for that date.

## The systems

The systems use the resource names of the HL7 FHIR standard where they fit (Patient, Practitioner, PractitionerRole, Location, Organization, ServiceRequest for a referral, Appointment, Encounter, Coverage, Claim, ClaimResponse, AdverseEvent for an incident, DocumentReference). The organisation is not an implementation of that standard and claims no conformance. [OPEN-SOURCE-REVIEW.md](../OPEN-SOURCE-REVIEW.md) says what was read.

| System | Path | What it holds | Built in group |
|---|---|---|---|
| registry | `/registry` | The fixed register every other system reads: patients with their date of birth, coverage, contact preference and, where it applies, a safeguarding or vulnerability flag with its reason; practitioners with their role and specialty; locations (wards, beds, clinics); organisations (referring practices, payers) | 1 |
| access | `/access` | Referrals (service requests) with their urgency and the referral criteria; appointments; waiting list entries with the clock start, pauses and the target | 1 |
| inpatient | `/inpatient` | Encounters (admissions) with their expected date of discharge, the discharge criteria and what each record shows, beds and their state, transfers of care | 1 |
| revenue | `/revenue` | Coverage, prior authorisation requests with the payers' rules, claims with their lines, claim responses with denial reasons, coding queries with the invented code table, patient bills and letters | 2 |
| quality | `/quality` | Incident reports with the incident framework, audit samples with the audit standards, practitioner credentialing files with the privileges rules, and the patient and staff guide as numbered sections | 3 |

The register is fixed in `demo-health/health_demo/seed_registry.py`, built with group 1: every system reads it and none changes it. Only the systems the twelve agents need are built.

### Ids, fixed

| Record | Ids | System |
|---|---|---|
| Patient | PAT-1101 to PAT-1199 | registry |
| Practitioner | PRC-201 to PRC-299 | registry |
| Location (ward, bed, clinic) | WRD-31 to WRD-39; BED-3101 to BED-3999 (the ward's number and two digits); CLN-41 to CLN-43 | registry |
| Organisation (practice, payer) | ORG-501 to ORG-599 | registry |
| Referral, referral criterion | REF-6101 to REF-6199; RC-1 to RC-9 | access |
| Appointment | APT-6201 to APT-6299 | access |
| Waiting list entry, waiting list rule | WLE-6301 to WLE-6399; WL-1 to WL-8 | access |
| Encounter (admission), discharge criterion | ENC-7101 to ENC-7199; DC-1 to DC-9 | inpatient |
| Capacity snapshot, escalation rule | CAP-<date> (a date with no snapshot is not held, for example CAP-2026-12-01); EL-1 to EL-6 | inpatient |
| Service (a clinical service with its age range, pathway and required items) | named, no id; fixed in 01 | access |
| Coverage | COV-8001 to COV-8099 | revenue |
| Prior authorisation request, payer rule | PA-8101 to PA-8199; PR-1 to PR-9 | revenue |
| Claim, claim response | CLM-8201 to CLM-8299; CRS-8301 to CRS-8399 | revenue |
| Coding query, code | CQ-8401 to CQ-8499; codes HX-<letters><digits> | revenue |
| Patient bill, letter | BIL-8501 to BIL-8599; LTR-8601 to LTR-8699 | revenue |
| Denial rule, coding rule, billing rule | DN-1 to DN-9; CO-1 to CO-9; BL-1 to BL-9 | revenue |
| A payer's reason code | MHF-, HHI-, TMH- and digits (the payer's own, invented) | revenue |
| Incident report, incident rule | INC-9101 to INC-9199; IF-1 to IF-9 | quality |
| Audit sample, audit standard | AUD-9201 to AUD-9299; AS-1 to AS-9 | quality |
| Credentialing file, privileges rule | CRD-9301 to CRD-9399; CP-1 to CP-9 | quality |
| Guide section | GS-1 to GS-40 | quality |

The id ending in 99 of each record kind is the id that is not held (PAT-1199, REF-6199, WLE-6399, ENC-7199, PA-8199, CLM-8299, CQ-8499, BIL-8599, INC-9199, AUD-9299, CRD-9399). Each group adds plain records in its own part of a range, given in its area file. Record set names start with the system's two letters: `rg_`, `ac_`, `ip_`, `rv_`, `ql_`. A system reads another system's records with `.get(..., {})`, so each works while another is a stub.

The codes are invented: an `HX-` code table of the organisation's own, for procedures and diagnoses. No real code set, no real drug, no real device is named.

## Rules every system keeps

These are the telecom, utilities and government packs' rules, unchanged. Each cost a failed test round in an earlier pack.

1. **The system does the sums.** Every total, count, difference, percentage, length of stay, week waited, working day, deadline and amount is returned as a figure, with a sentence where a rule turns on it. A value exactly on a limit falls one way everywhere, and the operation's description says which way.
2. **No text in the data counts time or names a weekday.** Dates are written out (27 Nov 2026), times as 14:05, built from the organisation's date. A test checks this, and a second test builds the data for another date.
3. **One read gives one whole case.** An agent calls one tool at most eight times a turn.
4. **A search matches any word**, and lists everything when the text is empty.
5. **A saved draft is not part of a record's read.** The read gives `drafts_on_file`; a separate read lists the drafts.
6. **A draft changes nothing else.** Its summary ends in "(draft)". A change is a separate operation for a named person, refused with 409 and a plain sentence when a precondition fails; its summary ends in "(change)". A look-up sent as a POST ends in "(reads only)".
7. **A save is forgiving and exact.** Few required fields; every fixed choice is the plain words an agent writes in its reply; a refusal names what was wrong and says nothing was saved.
8. **Nothing found is an answer.** A record not held: 404 with the id written out. An empty search: 200, an empty list and a sentence. An absent figure is "cannot be told", never zero.
9. **What the organisation worked out is kept apart** from what a referrer, a payer, a patient or a clinician sent, under `added_by_the_organisation` or a name ending in `_worked_out`.
10. **No operation decides for a person.** Changes need a named person and no draft reaches them.
11. **Silence, a rule that must not fire, and two records that disagree are designed in.**
12. **Everything is invented.** No real hospital, payer, regulator, law, code set, drug, device, product or person. People are named by role; a named person appears only where a record needs one, with an invented name.

## Rules every agent keeps

- It prepares, and a named clinician or officer decides. No agent gives clinical advice, makes a diagnosis, prescribes, accepts or rejects a referral, books or cancels an appointment, discharges a patient, sends a prior authorisation request, appeals or writes off a claim, assigns a code, sends a bill or a letter, grades an incident, passes an audit or grants a privilege.
- It judges no clinical question and no person. It names no cause, no fault and no risk the records do not show. A safeguarding flag or a vulnerability is given as the record that holds it.
- It counts nothing and adds up nothing: every figure is the system's.
- It writes dates as 27 Nov 2026 and times as 14:05, shows no field name with an underscore, writes yes or no facts as words, and never mentions the count of drafts on file.
- Where two records disagree, each account stands after the id of the record that gives it, and neither is chosen. Where the rules are silent it says so, and does not guess.
- A record not held: a set reply that writes out the id, and nothing more is read.
- Set sentences, in quotation marks in the instructions, for "nothing connected" and for every refusal, and one for any question that asks for clinical advice.
- A patient with a safeguarding or vulnerability flag is always named in a row of its own, with the register's reason.

## The reply shape of an agent behind a desk

The same shape as the telecom, utilities and government packs. The exceptions come first (nothing connected; a record not held; asked for something it does not do; a follow-up question), each a short reply with no heading and no table. Otherwise:

1. The heading `Summary`, then at most six lines: the case, what the records show, what a person must decide. The last line starts `Saved:` and says whether the draft was saved and its version, or what the system said.
2. A blank line, then the heading the area file gives, of the form `Draft <thing>. For the <role>. Not issued.`
3. One Markdown table with the columns the area file names, one row per finding. The first column is always `#`, the row number: the desk reads a table by a header that starts with it. The last column is always `Mark`, and at most five columns stand between `#` and `Mark` (the desk engine reads no more). A cell is one line; several items are separated by semicolons; an empty cell holds `-`, and no other cell starts with a dash. The Mark column holds exactly one of the area file's marks, in lower case.
4. Only where the area file names one: a heading for the long writing (the letter), then the writing.
5. A blank line, then the last line, which starts `Proposal:` and is exactly one of the area file's proposals.

## Types and forms

Eleven of the twelve agents are workflow agents. Each is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it so that staff start it from Work Room, Automations with a form, and a clock or an event can start it. Across the eleven: six are started by an event, three by a clock (Waiting List Validation each week, the Capacity Huddle Summary each morning, Clinical Audit Sample Check each month), and two by a call from another system (Coding Query Review, called by the coding system, and Claim Denial Review, called when a claim response arrives with a denial). The wrapper of Patient Bill Explanation has an approval step: the billing team leader approves the letter before it is sent. Patient and Staff Guide Q&A is a chat agent with no wrapper.
