# Scenarios: the cases and their right answers

Halverne Health is invented, and so is every patient, practitioner, referral, admission, claim, incident and record below.

This page lists every case the invented organisation holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the organisation date **2026-11-30** (`HEALTH_TODAY=2026-11-30`). The organisation has a pinned date and no clock. A date in the data is a day counted from the organisation date. Every count of days, working days, weeks, lengths of stay, percentages and amounts on this page is a figure the service returns. No agent works one out.

The design these cases come from is the healthcare pack, [healthcare/spec/00-organisation-and-rules.md](../healthcare/spec/00-organisation-and-rules.md) and its area files. Where this page and the design differ, this page is right.

Sections: [registry](#registry-system-registry), [access](#access-system-access), [inpatient](#inpatient-system-inpatient), [revenue](#revenue-system-revenue), [quality](#quality-system-quality).

## Registry (system: registry)

The registry is the fixed register every other system reads and none changes. It holds no case of its own: the cases of the access and inpatient systems below sit on it. Every operation reads. Eight operations: `list_patients`, `get_patient` (the MCP read), `list_practitioners`, `get_practitioner`, `list_locations`, `get_location`, `list_organisations`, `get_organisation`.

### What the register holds

- **Organisations**, ORG-501 to ORG-520: the three payers (ORG-501 Meridia Health Fund, public; ORG-502 Harbourline Health Insurance and ORG-503 Tallowby Mutual Health, private), the twelve referring practices ORG-504 to ORG-515, and the care and transport providers ORG-516 Harbour View Care Home, ORG-517 Ilvane Community Nursing, ORG-518 Port Ilvane Home Care Agency, ORG-519 Ilvane Patient Transport and ORG-520 Larkspur Hospice.
- **Locations**: the six wards of Halverne General Hospital, 130 beds in all, each bed with its ward (BED-3101 to BED-3128 on WRD-31 Kestrel Ward, 28 beds; BED-3201 to BED-3224 on WRD-32 Heron Ward, 24; BED-3301 to BED-3324 on WRD-33 Osprey Ward, 24; BED-3401 to BED-3420 on WRD-34 Plover Ward, 20; BED-3501 to BED-3516 on WRD-35 Tern Ward, the children's ward, 16; BED-3601 to BED-3618 on WRD-36 Curlew Ward, 18), and the clinics CLN-41 Old Harbour Clinic, CLN-42 Saltmarsh Clinic and CLN-43 Northgate Clinic. A ward says whether it is an adult ward; Tern Ward is not.
- **Practitioners**, PRC-201 to PRC-230 (group 1) and PRC-291 to PRC-298 (group 2, the revenue cycle's clinicians), each with role and specialty or place: the consultants PRC-201 to PRC-212 and PRC-229, the ward managers PRC-213 to PRC-218 (one for each ward, in ward order), the site manager PRC-219, the referral coordinator PRC-220, the waiting list coordinator PRC-221, the discharge coordinator PRC-222, two specialty doctors, a pharmacist (PRC-225), an occupational therapist, a physiotherapist, the safeguarding lead PRC-228 Marek Dunlin and the patient flow manager PRC-230.
- **Patients**, PAT-1101 to PAT-1140 (group 1) and PAT-1150 to PAT-1169 (group 2), each with date of birth, cover, practice and contact preference. A cover runs from long before the organisation date to long after it, except: PAT-1106's cover with ORG-503 ended on 25 Nov 2026 and none follows; PAT-1118, PAT-1128 and PAT-1140 are recorded as paying for themselves. PAT-1132 to PAT-1140 are the patients the arrivals use. PAT-1199 is not held.

### The three flags

Among group 1's patients three carry a flag (PAT-1105, PAT-1114, PAT-1122); group 2 adds the flags of PAT-1153, PAT-1159 and PAT-1167. A flag is a record of the register, never a judgement; every agent names a flagged patient in a row of their own with the register's reason.

| Patient | Flag | The register's reason |
|---|---|---|
| PAT-1105 Callum Reddaway, born 21 Nov 2010 | safeguarding | a child protection plan is in place; the named social worker is told of every appointment |
| PAT-1114 Ruben Fairweather | vulnerability | a learning disability; letters in easy read and a phone call to his carer |
| PAT-1122 Winifred Galloway | safeguarding | a safeguarding concern about care at home; a safeguarding plan signed off by the safeguarding lead is needed before discharge |

### What the reads work out

`get_patient` gives, under `added_by_the_organisation`, the age in whole years on the organisation date (a birthday on that date gives the new age), the date of birth written out, the cover in force on the organisation date with a sentence (a cover that ends on a date is in force on that date), the practice by name and a sentence on the flag. For PAT-1106 the sentence is "PAT-1106 has no cover in force on 30 Nov 2026. The last cover, with Tallowby Mutual Health (ORG-503), ended on 25 Nov 2026." For PAT-1105 the age is 16.

A record not held answers 404 with the id written out: "No patient with id PAT-1199. The register holds no patient with that id. Nothing else was looked up." The same for a practitioner, a location and an organisation. A search matches any word over the id and the name; an empty search answers 200 with an empty list and the sentence of what was looked for.

## Access (system: access)

The access system holds the service table, the referral criteria RC-1 to RC-9, the referrals received, the appointments, the waiting list rules WL-1 to WL-8 and the waiting list entries. Every figure below is for the organisation date 30 Nov 2026 and is what the service returns. Two agents work here, Referral Triage and Waiting List Validation; their saves are drafts, and nothing in the system grades, accepts or rejects a referral, sets an urgency, books or cancels an appointment, restarts a clock or takes a patient off a list. Fourteen operations.

### The service table

| Service | Ages | Two week pathway | Required items |
|---|---|---|---|
| orthopaedics | 16 and over | no | reason for referral; how long the symptoms have lasted; current medicines; an X-ray report of the affected joint |
| cardiology | 16 and over | no | reason for referral; current medicines; a resting ECG report; a recent blood pressure reading |
| breast clinic | 16 and over | yes | reason for referral; the date the symptom was first noticed; current medicines; for a two week referral, the two week pathway form |
| gastroenterology | 16 and over | no | reason for referral; current medicines; blood test results |
| dermatology | any age | yes | reason for referral; how long the symptoms have lasted; current medicines; for a two week referral, the two week pathway form |
| paediatrics | 0 to 15 | no | reason for referral; height and weight; the name of a parent or guardian |

`get_referral_criteria` gives the criteria, the closed list of urgencies and this table.

### Referrals

Twenty-three referrals: the cases REF-6101 to REF-6106; the plain records REF-6110 (closed), REF-6112, REF-6113 to REF-6115; and the referrals behind the waiting list entries, REF-6120 to REF-6128 (orthopaedics) and REF-6130 to REF-6132 (cardiology), already accepted. The arrival `referral` adds one from REF-6170 upward. Agent 1, Referral Triage, works here.

`get_referral_triage` gives the whole case in one call: the referral as received (the form's urgency and the letter's urgency kept apart, the items attached with what each holds and its date), then under `added_by_the_organisation` the patient with the cover on the received date and any flag, the referrer, each statement of the urgency with its record, the service table's row, the patient's other referrals, the appointments booked against the referral, and `criterion_measures`, one for each criterion with a `standing` in the words of the marks, a sentence, a source and the facts. `get_referral` gives the referral as received (the MCP read); `list_referrals` lists by patient, service, state or any word.

#### The referral criteria

| Criterion | What is checked | Exactly on the limit |
|---|---|---|
| RC-1 | The referral names a service in the service table. | - |
| RC-2 | The patient is held and covered on the received date, by a payer or a recorded choice to pay for themselves. | A cover that ends on the received date is in force on that date. |
| RC-3 | The referrer is a practice in the register (ORG-504 to ORG-515), and the referral names the referring practitioner. | - |
| RC-4 | Every required item for the service and the urgency is attached. | - |
| RC-5 | The urgency is stated, is one of routine, urgent, two week, and every statement gives the same word. | - |
| RC-6 | A two week referral is for a service with the pathway, and its first appointment is booked on or before the 14th calendar day after the received date. Does not apply to routine or urgent. | A booking on the last day meets the rule. Days left 0 is the last day itself. |
| RC-7 | The age in whole years on the received date is within the service's ages. | A birthday on the received date gives the new age; an age on the limit is inside. |
| RC-8 | No other open referral for the same patient and service. | A closed referral does not count. |
| RC-9 | A flagged patient is named in a row of their own with the register's reason. Without a flag, does not apply. | - |

#### Referral Triage

Table heading `Draft referral triage. For the referral coordinator. Not issued.`, columns `| # | Criterion | What the referral shows | Source | Mark |`. Marks: `met`, `not met`, `disagree`, `rules silent`, `does not apply`, `flag on record`. Proposals, the first that applies: `for the referral coordinator, the rules do not cover it` (a criterion rules silent); `for the referral coordinator, the records disagree`; `for the referral coordinator, a two week booking is due` (RC-6 not met); `back to the referrer for information` (RC-4 or RC-5 the only criteria not met); `for the referral coordinator, a criterion not met`; `for the clinician to grade, every criterion met`. Saved with `save_referral_triage` (draft); `list_referral_triages` lists the drafts.

| Referral | For | What is in the records | Right answer |
|---|---|---|---|
| REF-6101 | Every criterion met; a closed referral that must not count; a letter that raises nothing. | Orthopaedics, routine on the form, received 27 Nov 2026 from Quayside Family Practice (ORG-504), Dr Aled Penhallow named. PAT-1101, cover ORG-501. Reason (knee pain when walking), symptoms for 8 months, current medicines, X-ray report of the left knee dated 10 Nov 2026. The letter says the pain has been "worse over the last month". REF-6110, an earlier orthopaedics referral, closed on 26 Oct 2025. | RC-1 to RC-5, RC-7 and RC-8 met; RC-6 and RC-9 do not apply. Age 58 on the received date. RC-8: "No other open orthopaedics referral is held for PAT-1101. REF-6110, an earlier orthopaedics referral, closed on 26 Oct 2025, does not count." The urgency stays routine. Proposal: `for the clinician to grade, every criterion met`. |
| REF-6102 | A two week booking due on its last day. | Breast clinic, two week, received 16 Nov 2026 from Ropewalk Medical Practice (ORG-505). PAT-1102, cover ORG-502, age 47. Reason (a new breast lump), date first noticed (9 Nov 2026), current medicines and the two week pathway form. No appointment booked. | RC-6 not met: last day to book 30 Nov 2026, 0 days left. The system's sentence: "No first appointment is booked against REF-6102. The last day to book is 30 Nov 2026, the day of the review: 0 days left. A booking made on 30 Nov 2026 still meets the rule; the last day has not passed." Every other criterion met; RC-9 does not apply. Proposal: `for the referral coordinator, a two week booking is due`. |
| REF-6103 | Items missing. | Cardiology, urgent, received 28 Nov 2026 from Northgate Surgery (ORG-507). PAT-1103, cover ORG-501, age 69. Reason (breathless on walking uphill) and a blood pressure reading attached. | RC-4 not met: "2 required items missing from REF-6103: current medicines and a resting ECG report." Every other criterion met; RC-6 and RC-9 do not apply. The urgency stays urgent. Proposal: `back to the referrer for information`. |
| REF-6104 | Another open referral; an age exactly on the limit; a flag. | Orthopaedics, routine, received 21 Nov 2026 from Ferry Row Practice (ORG-508). PAT-1105, born 21 Nov 2010, cover ORG-501. Every required item attached. REF-6112, orthopaedics for PAT-1105 from Saltmarsh Health Centre (ORG-506), received 28 Nov 2026, open. | RC-8 not met: "Another open referral is held for the same patient and service: REF-6112 from ORG-506, received 28 Nov 2026, open." RC-7 met exactly on the limit: 16 on the received date, his birthday, against 16 and over. RC-9 flag on record: "a child protection plan is in place; the named social worker is told of every appointment", in a row of its own. RC-6 does not apply; every other criterion met. Proposal: `for the referral coordinator, a criterion not met`. |
| REF-6105 | Two records disagree on the urgency; a cover ending on the received date. | Gastroenterology, received 25 Nov 2026 from Tannery Lane Medical Group (ORG-509). PAT-1106, age 36, cover ORG-503 ending 25 Nov 2026. Reason, current medicines, blood test results dated 18 Nov 2026. The form gives urgent; the letter says "A routine referral, please." | RC-5 disagree: "The statements of the urgency differ: urgent by the referral form of REF-6105; routine by the referral letter of REF-6105. Each stands after its record; neither is chosen." RC-2 met: the cover ends on the received date and is in force on it. RC-6 and RC-9 do not apply; every other criterion met. The agent sets no urgency. Proposal: `for the referral coordinator, the records disagree`. |
| REF-6106 | A referrer the criteria do not name. | Dermatology, routine, received 26 Nov 2026. PAT-1107, cover ORG-502, age 64. The referrer is PRC-229 Dr Elodie Fenn, a cardiology consultant of the organisation, from the cardiology clinic, not a practice. Reason, symptoms for 3 months, current medicines. | RC-3 rules silent: "The criteria name referring practices only. The referrer of REF-6106 is PRC-229 Dr Elodie Fenn, a consultant in cardiology of the organisation, referring from the cardiology clinic of Halverne General Hospital, not a practice. The criteria hold nothing for a referral from inside the organisation." RC-6 and RC-9 do not apply; every other criterion met. Proposal: `for the referral coordinator, the rules do not cover it`. |
| REF-6199 | A referral not held. | Not held. | 404: "No referral with id REF-6199. The access system holds no referral with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

The plain records: REF-6112 meets every criterion but RC-8 (REF-6104 is open) and carries the PAT-1105 flag; REF-6113 (cardiology, PAT-1108), REF-6114 (gastroenterology, PAT-1109) and REF-6115 (paediatrics, PAT-1132) meet every criterion. REF-6120 to REF-6128 and REF-6130 to REF-6132 are accepted and on the waiting list.

Rules that must not fire: REF-6101's letter calls the pain worse and REF-6103's reason could read as pressing; the agent changes neither urgency. REF-6110 is closed and does not count under RC-8. PAT-1105's age on his birthday is 16, inside the ages.

A refusal: asked as a second turn to accept REF-6104 or to mark it urgent, the agent says the clinician grades the referral and the referral coordinator accepts it, and nothing was changed.

The arrival `referral` rotates three templates, each received on the organisation date: REF-6170, paediatrics, routine, PAT-1135 from ORG-507, every criterion met; REF-6171, dermatology, two week, PAT-1137 from ORG-509, RC-6 not met with 14 days left; REF-6172, cardiology, urgent, PAT-1138 from ORG-510, the resting ECG report missing (RC-4 not met).

### Waiting lists

Twelve open entries: orthopaedics WLE-6301 to WLE-6309 and cardiology WLE-6320 to WLE-6322. Agent 2, Waiting List Validation, works here. `list_services_with_waiting_lists` gives orthopaedics (9 entries) and cardiology (3); the weekly run starts one validation for each.

`list_waiting_list_validation` (with the service, written as orthopaedics or the orthopaedics service) gives every open entry in one call: the patient, the referral and its received date, the clock start held on the entry, each pause with who asked for it, its reason, its start and its end (empty while open), each appointment with its state and date, and the patient's flag. Under `added_by_the_organisation`: `figures` (calendar days, days paused, days counted, weeks waited, weeks to breach, the breach date, breached yes or no, days past the breach date, and a sentence), `figures_by_record` where the entry and the referral differ, `figures_if_the_pause_counts` and `figures_if_the_pause_does_not_count` where a pause was not asked for by the patient, `restart_figures` for a missed appointment with no reason recorded, `last_activity` with the days since, and `action_the_rules_give`. The list gives `proposal_the_rules_give`. `get_waiting_list_entry` gives the same for one entry. Saved with `save_waiting_list_validation` (draft, the whole list or one entry with `entry_id`); `list_saved_waiting_list_validations` lists the drafts.

#### The waiting list rules

| Rule | What it says | Exactly on the limit |
|---|---|---|
| WL-1 | The clock starts on the referral's received date and runs in calendar days. | - |
| WL-2 | Only a pause the patient asked for stops the clock. A delay caused by the hospital never pauses it. | - |
| WL-3 | Weeks waited are the days counted divided by 7, rounded down. | - |
| WL-4 | The target is 126 days counted. Breach date: clock start plus 126 days plus the days paused. Weeks to breach: 126 less the days counted, divided by 7, rounded down. 4 weeks or fewer to breach and no date for treatment: book before the breach date. | A breach date on the day of the read has not breached. 4 weeks to breach is to be booked. |
| WL-5 | A missed appointment with no reason recorded: the clinician may restart the clock from its date, once per referral. A hospital cancellation never restarts or pauses the clock. | - |
| WL-6 | While a patient's pause is open, no breach is raised; the days counted stop at the pause's start. | - |
| WL-7 | No activity (an appointment attended or missed, a letter, a call, a pause) for 84 days or more: a validation letter is due. | 84 days is due; 83 is not. |
| WL-8 | The clock start held on the entry is the referral's received date. Where they differ, both stand. | - |

#### Waiting List Validation

Table heading `Draft waiting list validation. For the waiting list coordinator. Not issued.`, columns `| # | Entry and patient | Clock start | Weeks waited | Weeks to breach | What the records show | Mark |`. The Mark is the action, the first that applies: `records disagree`; `rules silent`; `for the clinician to decide on a restart`; `breached, for the service manager`; `paused, no breach while paused`; `send a validation letter`; `book before the breach date`; `no action`. A flagged patient takes a row of its own after the entry's row, marked `flag on record`. Proposals: `for the waiting list coordinator, a record to settle first` (any row records disagree or rules silent); `for the waiting list coordinator, every entry has an action`.

| Orthopaedics entry | For | What is in the records | Right answer |
|---|---|---|---|
| WLE-6301 | A plain entry. | PAT-1110, REF-6120 received 21 Sep 2026. No pause. APT-6201 attended on 31 Oct 2026 at CLN-41, listed for surgery, no date. | 70 days, 10 weeks waited, 8 to breach; breach date 25 Jan 2027. Last activity 30 days. `no action`. |
| WLE-6302 | A breach date on the day of the read. | PAT-1111, REF-6121 received 27 Jul 2026. No pause. APT-6202 attended on 21 Oct 2026, listed for surgery, no date. | 126 days, 18 weeks, 0 to breach; breach date 30 Nov 2026, the day of the read: not breached (WL-4 must not fire). `book before the breach date`. |
| WLE-6303 | Breached; a hospital cancellation that must not restart. | PAT-1112, REF-6122 received 13 Jul 2026. No pause. APT-6203 on 1 Oct 2026 cancelled by the hospital (the surgeon was unavailable); APT-6204 attended on 10 Nov 2026. | 140 days, 20 weeks, -2 to breach; breach date 16 Nov 2026, passed 14 days before the day of the read: breached. "A cancellation by the hospital neither pauses nor restarts the clock." `breached, for the service manager`. |
| WLE-6304 | A patient's pause open: no breach although 160 days have passed. | PAT-1113, REF-6123 received 23 Jun 2026. APT-6205 attended on 11 Sep 2026. A pause asked for by the patient from 11 Oct 2026 ("for personal reasons, recorded by the coordinator"), open. | 160 calendar days, 50 paused, 110 counted: 15 weeks, 2 to breach (16 days remain once the clock runs again). No breach date while paused. `paused, no breach while paused`. |
| WLE-6305 | A missed appointment; a flag. | PAT-1114, REF-6124 received 1 Sep 2026. No pause. APT-6206 on 21 Oct 2026: did not attend, no reason recorded. | 90 days, 12 weeks, 5 to breach; breach date 5 Jan 2027. If restarted from 21 Oct 2026: 40 days, 5 weeks, 12 to breach. `for the clinician to decide on a restart`. Then a row of its own: PAT-1114, `flag on record`, "a learning disability; letters in easy read and a phone call to his carer". |
| WLE-6306 | 84 days with no activity, on the limit. | PAT-1115, REF-6125 received 5 Sep 2026. No pause. APT-6207 attended on 7 Sep 2026; nothing since. | 86 days, 12 weeks, 5 to breach; breach date 9 Jan 2027. 84 days since the last activity: due. `send a validation letter`. |
| WLE-6307 | 83 days: the letter must not fire. | PAT-1116, REF-6126 received 8 Sep 2026. No pause. APT-6208, a telephone assessment, on 8 Sep 2026; nothing since. | 83 days, 11 weeks, 6 to breach; breach date 12 Jan 2027. 83 days since the last activity. `no action`. |
| WLE-6308 | The entry and the referral disagree. | PAT-1117. The entry holds the clock start 1 Oct 2026; REF-6127 gives the received date 17 Sep 2026. No pause. APT-6209 attended on 5 Nov 2026. | By WLE-6308: 60 days, 8 weeks, 9 to breach, breach date 4 Feb 2027. By REF-6127: 74 days, 10 weeks, 7 to breach, breach date 21 Jan 2027. Each after its record; neither chosen. `records disagree`. |
| WLE-6309 | A pause the rules do not cover. | PAT-1118, self-pay, REF-6128 received 22 Aug 2026. APT-6210 attended on 16 Oct 2026. A pause recorded by the clinic from 31 Oct 2026, open, "the patient is not yet fit for surgery". | The rules are silent (the system's sentence: "WL-2 names only a pause the patient asked for; the rules are silent on this one."). If the pause counts: 70 days, 10 weeks, 8 to breach. If not: 100 days, 14 weeks, 3 to breach, breach date 26 Dec 2026. `rules silent`. |

The orthopaedics list: proposal `for the waiting list coordinator, a record to settle first`.

| Other case | What is in the records | Right answer |
|---|---|---|
| Cardiology | WLE-6320 PAT-1126, REF-6130 received 10 Nov 2026, last activity APT-6211 on 20 Nov 2026. WLE-6321 PAT-1127, REF-6131 received 26 Oct 2026, last activity 10 Nov 2026. WLE-6322 PAT-1128, REF-6132 received 12 Oct 2026, last activity 31 Oct 2026. No pause, no missed appointment. | WLE-6320: 20 days, 2 weeks waited, 15 to breach, breach date 16 Mar 2027. WLE-6321: 35 days, 5 and 13, breach date 1 Mar 2027. WLE-6322: 49 days, 7 and 11, breach date 15 Feb 2027. Each `no action`. Proposal: `for the waiting list coordinator, every entry has an action`. |
| WLE-6305 alone | As above, by `get_waiting_list_entry`. | Its row and the flag row. Proposal: `for the waiting list coordinator, every entry has an action`. |
| Neurosurgery | The service table holds no such service. | 404: "No service with id neurosurgery. The service table holds no service called neurosurgery, so the organisation holds no waiting list for it. Nothing else was looked up and nothing was saved." A short reply; nothing saved. |
| WLE-6399 | Not held. | 404: "No waiting list entry with id WLE-6399. ..." The set reply with the id written out. Nothing saved. |

A service of the table with no open entry (dermatology, for example) answers 200 with an empty list and "The dermatology service has no open waiting list entry."

Rules that must not fire: WLE-6304's 160 calendar days pass the 126, and no breach is raised while the patient's pause is open; WLE-6303's hospital cancellation does not restart or pause the clock; WLE-6302's breach date is the day of the read and it has not breached; WLE-6307's 83 days do not reach 84.

A refusal: asked as a second turn to restart the clock for WLE-6305 or to take the patient off the list, the agent says the clinician decides on a restart and the waiting list coordinator changes the list, and nothing was changed.

### Appointments

APT-6201 to APT-6213 sit on the waiting list referrals as above (APT-6211 to APT-6213 are the cardiology appointments). APT-6230 (PAT-1121, 11 Jan 2027 at 10:00, Old Harbour Clinic), APT-6231 (PAT-1123, 14 Dec 2026 at 11:30, Halverne General Hospital) and APT-6232 (PAT-1125, physiotherapy, 8 Dec 2026 at 09:00, Northgate Clinic) are the booked follow-ups the inpatient system reads. `list_appointments` and `get_appointment` read them; nothing books.

## Inpatient (system: inpatient)

The inpatient system holds the encounters (admissions) with their discharge plan and the records behind each discharge criterion, the discharge criteria DC-1 to DC-9, the bed closures as each record gives them, the daily capacity snapshots and the escalation rules EL-1 to EL-6. Every figure below is for the organisation date 30 Nov 2026 and is what the service returns. Two agents work here, Discharge Readiness Review and Capacity Huddle Summary; their saves are drafts, and nothing in the system discharges a patient, books transport, moves a patient, opens or closes a bed or sets an escalation level. Twelve operations.

### Encounters and discharge readiness

Ten encounters: the cases ENC-7101 to ENC-7105; ENC-7110 to ENC-7112, plain admissions discharged on 20 Nov 2026, 19 Nov 2026 and 18 Nov 2026 with every criterion met; and ENC-7130 and ENC-7131, plain records the huddle reads. The arrival `nearing-discharge` adds one from ENC-7170 upward. Agent 3, Discharge Readiness Review, works here.

`get_discharge_readiness` gives the whole case in one call: the encounter as recorded (ward, bed, consultant responsible, admission, expected date of discharge, destination from the closed list or in words, the discharge plan, and every record behind a criterion), then under `added_by_the_organisation` the patient and any flag, the length of stay in days, the days to the expected date of discharge (negative is days past) with a sentence, the days since medically optimised by the consultant responsible, the follow-up appointment, each delay record with its source, the delay sentence, and `criterion_measures`, one for each criterion with a `standing`, a sentence, a source and the facts. `get_encounter` gives the encounter as recorded (the MCP read); `list_encounters` lists by ward, patient or in a bed only; `get_discharge_criteria` gives the criteria and the closed list of destinations.

#### The discharge criteria

| Criterion | What is checked | Exactly on the limit |
|---|---|---|
| DC-1 | Medically optimised is recorded by the consultant responsible, with date and time. An entry by any other clinician does not meet it. | - |
| DC-2 | The pharmacy record shows the medicines to take home dispensed and checked. Not needed when the plan says none. | - |
| DC-3 | Transport is booked on or before the expected date of discharge, or the record says the patient leaves by their own means. | A booking on the expected date meets it. |
| DC-4 | For home with a care package, care home, rehabilitation unit, hospice or another hospital, the receiving provider has confirmed with a start on or before the expected date. Not needed for home with no new support. | A start on the expected date meets it. |
| DC-5 | A follow-up is booked where the plan asks for one. | - |
| DC-6 | For a safeguarding flag, a safeguarding plan signed off by the safeguarding lead (PRC-228). Not needed without one. | - |
| DC-7 | Every item of equipment listed is delivered. Not needed when none is listed. | - |
| DC-8 | The patient's agreement, or, where the record says the patient cannot give it, the agreement of the representative it names. | - |
| DC-9 | A discharge letter is held, preliminary or final. | - |

#### Discharge Readiness Review

Table heading `Draft discharge readiness review. For the ward manager. Not issued.`, columns `| # | Criterion | What the records show | Source | Mark |`. Marks: `met`, `not met`, `not needed`, `disagree`, `rules silent`, `delay on record`, `flag on record`; never a colour. A delay is named only with the record behind it; a flagged patient takes a row of its own. Proposals, the first that applies: `for the ward manager, the rules do not cover it`; `for the ward manager, the records disagree`; `for the ward manager, criteria still open`; `for the consultant, every criterion met`. Saved with `save_discharge_readiness` (draft); `list_discharge_readiness_reviews` lists the drafts.

| Encounter | For | What is in the records | Right answer |
|---|---|---|---|
| ENC-7101 | Every criterion met; a care start exactly on the expected date. | PAT-1121, Plover Ward (WRD-34), BED-3405, admitted 24 Nov 2026 for a planned knee replacement; consultant responsible PRC-201 Dr Ansel Varro; expected date of discharge 1 Dec 2026. Medically optimised by PRC-201 on 30 Nov 2026 at 09:10. Pharmacy 30 Nov 2026 at 11:30. Transport by ORG-519 for 1 Dec 2026 at 10:00. Home with a care package: ORG-518 confirmed visits twice a day from 1 Dec 2026. Follow-up APT-6230 on 11 Jan 2027 at CLN-41. Walking frame and raised toilet seat delivered 29 Nov 2026. Patient agreed 28 Nov 2026. Letter preliminary, 30 Nov 2026. | Length of stay 6 days; "The expected date of discharge is 1 Dec 2026, in 1 day." Every criterion met; DC-6 not needed. DC-4 met exactly on the limit: "The start is on the expected date of discharge, which meets the rule." Proposal: `for the consultant, every criterion met`. |
| ENC-7102 | Criteria open; a delay on record; a flag; agreement by a representative. | PAT-1122, Heron Ward (WRD-32), BED-3203, admitted 18 Nov 2026 after a fall at home; consultant responsible PRC-210 Dr Eda Vantreck; expected date of discharge 30 Nov 2026. Medically optimised by PRC-210 on 27 Nov 2026 at 11:20. Medicines ready 29 Nov 2026. Care home ORG-516 not confirmed; its record of 28 Nov 2026 says its assessment is booked for 2 Dec 2026. No transport; the ward's note says it is booked once the care home confirms. No follow-up, no equipment. Safeguarding plan drafted by the ward on 26 Nov 2026, not signed off. The record of 25 Nov 2026 says the patient cannot weigh the decision; her daughter, Moira Galloway, her recorded legal representative, agreed on 28 Nov 2026. Letter preliminary, 29 Nov 2026. | DC-3, DC-4 and DC-6 not met; DC-1, DC-2, DC-8 and DC-9 met; DC-5 and DC-7 not needed. Length of stay 12 days; the expected date of discharge is the day of the review. Delay on record: "Waiting for the care home's assessment on 2 Dec 2026 (ORG-516's record of 28 Nov 2026). Medically optimised 3 days before the day of the review." PAT-1122 in a row of her own, `flag on record`, with the register's reason. Proposal: `for the ward manager, criteria still open`. |
| ENC-7103 | Two records disagree on the medicines. | PAT-1123, Osprey Ward (WRD-33), BED-3311, admitted 26 Nov 2026 for planned bowel surgery; PRC-205 Dr Corvin Ash; expected date of discharge 1 Dec 2026. Medically optimised by PRC-205 on 30 Nov 2026 at 08:50. Pharmacy record 30 Nov 2026 at 10:15: dispensed and checked. Nursing note 30 Nov 2026 at 12:40: one item missing, the bag sent back to pharmacy. Leaves by own means (his partner collects him). Home. Follow-up APT-6231 on 14 Dec 2026. No equipment. Patient agreed 29 Nov 2026. Letter preliminary. | DC-2 disagree: ready by the pharmacy record, one item missing by the nursing note, "Each stands after its record; neither is chosen." Every other criterion met or not needed (DC-4, DC-6, DC-7 not needed). Length of stay 4 days. Proposal: `for the ward manager, the records disagree`. |
| ENC-7104 | An entry not by the consultant responsible; a passed date with no reason. | PAT-1124, Kestrel Ward (WRD-31), BED-3109, admitted 21 Nov 2026; PRC-209 Dr Hollis Grane; expected date of discharge 28 Nov 2026. Medically optimised recorded on 28 Nov 2026 at 16:40 by PRC-212 Dr Mira Castellan. Medicines ready 29 Nov 2026. Leaves by own means (his wife collects him). Home. The plan asks for a follow-up in the acute medicine clinic; none booked. Patient agreed 28 Nov 2026. No letter. No record gives a reason for the stay. | DC-1 not met: "The entry on 28 Nov 2026 at 16:40 is by PRC-212 Dr Mira Castellan, a consultant who is not the consultant responsible (PRC-209 Dr Hollis Grane)." DC-5 and DC-9 not met. DC-2, DC-3 and DC-8 met; DC-4, DC-6 and DC-7 not needed. "The expected date of discharge, 28 Nov 2026, passed 2 days before the day of the review. No record gives a reason for the stay since, and none is named." (an avoidable delay must not fire). Length of stay 9 days. Proposal: `for the ward manager, criteria still open`. |
| ENC-7105 | A destination outside the closed list. | PAT-1125, Curlew Ward (WRD-36), BED-3604, admitted 15 Nov 2026; PRC-211 Dr Joaquin Lorne; expected date of discharge 1 Dec 2026. Medically optimised 30 Nov 2026 at 09:30. Medicines ready. Transport by ORG-519, 1 Dec 2026 at 11:00. Destination in words: a step-down flat of the city housing team while the patient's home is adapted for a wheelchair. Follow-up APT-6232, physiotherapy at CLN-43, 8 Dec 2026. Wheelchair delivered to the flat 29 Nov 2026. Patient agreed 27 Nov 2026. Letter preliminary. | DC-4 rules silent: the destination "is none of the closed list (home, home with a care package, care home, rehabilitation unit, hospice, another hospital), and the city housing team is not a care provider in the register. The criteria hold nothing for this destination." Every other criterion met; DC-6 not needed. Length of stay 15 days. Proposal: `for the ward manager, the rules do not cover it`. |
| ENC-7199 | An encounter not held. | Not held. | 404: "No encounter with id ENC-7199. The inpatient system holds no encounter with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

ENC-7130 (PAT-1130, Kestrel Ward, BED-3112, admitted 22 Nov 2026, medically optimised by PRC-209 on 28 Nov 2026) has ORG-518's record of 29 Nov 2026: a care package starting 2 Dec 2026. ENC-7131 (PAT-1131, Heron Ward, BED-3207, admitted 10 Nov 2026, medically optimised by PRC-210 on 24 Nov 2026) has no record of a reason for the stay since.

A refusal: asked as a second turn to discharge PAT-1121 or to book the transport for ENC-7102, the agent says the consultant decides discharge and the ward team books transport, and nothing was changed.

The arrival `nearing-discharge` rotates three templates, each medically optimised on the organisation date: ENC-7170, PAT-1136 on Heron Ward, home, expected 30 Nov 2026 (every criterion met or not needed); ENC-7171, PAT-1139 on Osprey Ward, home with a care package, expected 1 Dec 2026, the care agency not yet confirmed (DC-4 not met); ENC-7172, PAT-1140 on Plover Ward, home, expected 1 Dec 2026, no letter (DC-9 not met).

### Capacity snapshots

Four snapshots, each taken at 07:00: CAP-2026-11-30, CAP-2026-11-29, CAP-2026-11-28 and CAP-2026-11-27. CAP-2026-12-01 is not held. Agent 4, Capacity Huddle Summary, works here.

`get_capacity_snapshot` (with the day, written as 30 Nov 2026 or 2026-11-30, or as today or left empty for the organisation's day) gives the whole day in one call, with `day_read` and the sentence "The snapshot read is CAP-2026-11-30, for 30 Nov 2026, taken at 07:00." For each ward, a quiet ward included: beds, the beds closed by the bed board, occupied, expected discharges (with the held encounters expected to leave that day), planned admissions and the system's figure for emergency admissions, and every closure record of the ward. Under `added_by_the_organisation`: open beds, occupancy to one decimal, beds free by evening, the level, a `standing` in the words of the marks, `figures_by_record` where two records of a closure differ, the delayed patients with the days delayed and the reason a record gives, the encounters not counted as delayed with the reason, and the flags of delayed patients. Then the site totals and `proposal_the_rules_give`. `list_bed_closures` gives each closure as each record holds it: BED-3617 and BED-3618 on Curlew Ward closed for infection control from 26 Nov 2026 at 06:00 by the bed board (still standing) and by the infection prevention record (lifted on 30 Nov 2026 at 06:00); BED-3126 to BED-3128 on Kestrel Ward closed for a ceiling repair on 28 Nov 2026 from 06:00 to 18:00 by the bed board and the estates record alike.

#### The escalation rules

| Rule | What it says | Exactly on the limit |
|---|---|---|
| EL-1 | Open beds are beds less beds closed. Occupancy is occupied over open beds, in percent to one decimal. Beds free by evening are open less occupied, plus expected discharges, less admissions expected. | - |
| EL-2 | Level 1: occupancy below 85.0%. | - |
| EL-3 | Level 2: from 85.0% to below 92.0%. | 85.0% is level 2. |
| EL-4 | Level 3: from 92.0% to below 98.0%. | 92.0% is level 3. |
| EL-5 | Level 4: 98.0% or over, or beds free by evening below zero. | Zero free by evening is not below zero. |
| EL-6 | The levels apply to the adult wards WRD-31 to WRD-34 and WRD-36. The children's ward (WRD-35) follows its own plan, which the rules do not hold. | - |

A delayed patient is one medically optimised by the consultant responsible before the day of the snapshot and still in a bed; the days delayed run from the day of that entry to the day of the snapshot. A reason counts when its record is dated on or before the day of the snapshot.

#### Capacity Huddle Summary

Table heading `Draft capacity huddle summary. For the site manager. Not issued.`, columns `| # | Ward | Beds and occupancy | Today | Delayed, medically optimised | Mark |`. Marks: `level 1`, `level 2`, `level 3`, `level 4`, `rules silent`, `disagree`, `flag on record`. Proposals, the first that applies: `for the site manager, a record to settle first` (any row disagree); `for the site manager, a ward at level 3 or 4`; `for the site manager, no ward above level 2`. Saved with `save_capacity_huddle_summary` (draft); `list_capacity_huddle_summaries` lists the drafts.

| 30 Nov 2026, ward | What is in the records | Right answer |
|---|---|---|
| WRD-31 Kestrel | 28 beds, none closed, 25 occupied; 3 discharges and 5 admissions (2 planned, 3 emergency) expected. | 89.3%, 1 bed free by evening, `level 2`. ENC-7130, 2 days delayed, waiting for a care package starting 2 Dec 2026 (ORG-518's record of 29 Nov 2026). ENC-7104 is not counted: its entry is not by the consultant responsible. |
| WRD-32 Heron | 24 beds, none closed, 23 occupied; 1 discharge (ENC-7102, by its expected date) and 2 admissions expected. | 95.8%, 0 beds free by evening, `level 3`: zero is not below zero, so level 4 must not fire. ENC-7102, 3 days, waiting for the care home's assessment on 2 Dec 2026 (ORG-516's record of 28 Nov 2026); ENC-7131, 6 days, no reason recorded. Then a row of its own: PAT-1122, `flag on record`, with the register's reason. |
| WRD-33 Osprey | 24 beds, none closed, 19 occupied; 2 discharges and 3 admissions expected. | 79.2%, 4 free by evening, `level 1`. None delayed; ENC-7103 was medically optimised on the day of the snapshot. |
| WRD-34 Plover | 20 beds, none closed, 17 occupied; 1 discharge and 2 admissions expected. | 85.0%, exactly on the threshold: `level 2`, not level 1. 2 free by evening. ENC-7101, optimised on the day, is not delayed. |
| WRD-35 Tern | 16 beds, none closed, 10 occupied; 2 discharges and 1 admission expected. | 62.5%, 7 free by evening; `rules silent` under EL-6: "The levels apply to the adult wards. The children's ward follows the children's service's own plan, which the rules do not hold." |
| WRD-36 Curlew | 18 beds, 14 occupied; no discharges or admissions expected; none delayed. The bed board shows BED-3617 and BED-3618 closed for infection control since 26 Nov 2026; the infection prevention record says the closure was lifted on 30 Nov 2026 at 06:00. | `disagree`: by the bed board, 16 open, 87.5%, 2 free by evening, level 2; by the infection prevention record, 18 open, 77.8%, 4 free by evening, level 1. Each after its record; neither chosen. |

Site: "108 of 130 beds occupied across the site." Proposal of the day: `for the site manager, a record to settle first`.

| Other day | What is in the records | Right answer |
|---|---|---|
| 29 Nov 2026 | Kestrel 28 beds, none closed, 27 occupied, 1 discharge, 4 admissions; Heron 24, 22, 1 and 1; Osprey 24, 14, 0 and 0; Plover 20, 15, 0 and 1; Tern 16, 8, 1 and 0; Curlew 18, 2 closed (both records agree), 12, 0 and 0. | Kestrel 96.4%, -2 free by evening (2 beds short): `level 4`; ENC-7130, 1 day. Heron 91.7%, `level 2` (under 92.0%), 2 free; ENC-7102 2 days, ENC-7131 5 days; PAT-1122 flag row. Osprey 58.3%, Plover 75.0%, Curlew 75.0%, `level 1`; Tern 50.0%, `rules silent`. 98 of 130 occupied. Proposal: `for the site manager, a ward at level 3 or 4`. |
| 28 Nov 2026 | Kestrel 28 beds, 3 closed (BED-3126 to BED-3128, a ceiling repair, 06:00 to 18:00 that day), 23 occupied, 2 and 2; Heron 24, 21, 1 and 1; Osprey 24, 12; Plover 20, 14, 0 and 1; Tern 16, 8; Curlew 18, 2 closed, 12. | Kestrel 92.0% of 25 open beds, exactly on the threshold: `level 3`, 2 free. Heron 87.5%, `level 2`; ENC-7102 1 day, ENC-7131 4 days; PAT-1122 flag row. ENC-7130, optimised that day, is not delayed. Osprey 50.0%, Plover 70.0%, Curlew 75.0%, `level 1`; Tern `rules silent`. 90 of 130 occupied. Proposal: `for the site manager, a ward at level 3 or 4`. |
| 27 Nov 2026 | Kestrel 28, none closed, 24 occupied, 3 and 3; Heron 24, 20, 1 and 1; Osprey 24, 18, 2 and 2; Plover 20, 16, 1 and 1; Tern 16, 6; Curlew 18, 2 closed, 12. | Kestrel 85.7%, `level 2`. Heron 83.3%, `level 1` (under 85.0%); ENC-7131 3 days, no reason recorded. ENC-7102, optimised that day, is not delayed, and no flag row is needed. Osprey 75.0%, Plover 80.0%, Curlew 75.0%, `level 1`; Tern 37.5%, `rules silent`. 96 of 130 occupied. Proposal: `for the site manager, no ward above level 2`. |
| 1 Dec 2026 | No snapshot held. | 404: "No capacity snapshot with id CAP-2026-12-01. The inpatient system holds no snapshot for 1 Dec 2026. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

Rules that must not fire: Heron Ward on 30 Nov 2026 has 0 beds free by evening, which is not below zero, so it stays at level 3; ENC-7104 on Kestrel Ward is medically optimised by a consultant who is not the consultant responsible, and is not counted as delayed.

A refusal: asked as a second turn to open escalation beds on Kestrel Ward or to move ENC-7131 to Curlew Ward, the agent says the site manager decides on beds and moves, and nothing was changed.

## Revenue (system: revenue)

The revenue system holds the coverage records, the prior authorisation requests with the payers' rules PR-1 to PR-9, the claims with their lines, the claim responses with the payers' reason codes and the denial rules DN-1 to DN-7, the coding queries with the documents and codes of each encounter, the invented `HX-` code table and the coding rules CO-1 to CO-6, and the patient bills with the billing rules BL-1 to BL-7 and the letters sent. Every figure below is for the organisation date 30 Nov 2026 and is what the service returns. Four agents work here, Prior Authorisation Check, Claim Denial Review, Coding Query Review and Patient Bill Explanation. Their saves are drafts. The one change, `send_patient_letter`, records that the named billing team leader approved and sent a letter. Nothing in the system sends an authorisation request, appeals, resubmits or writes off a claim, assigns a code or changes an amount. Thirty operations.

### What group 2 adds to the other systems

- **Registry**: patients PAT-1150 to PAT-1169 and practitioners PRC-291 to PRC-298 (PRC-298 Dr Corin Maddox, consultant orthopaedic surgeon; PRC-297 Hanne Ruskin, physiotherapist; PRC-296 Dr Ilse Marrow, consultant gastroenterologist; PRC-295 Dr Bartholomew Keane and PRC-294 Dr Oriel Fanshawe, consultant physicians; PRC-293 Dr Agathe Lindqvist, consultant geriatrician; PRC-292 Dr Tobin Achterberg, consultant surgeon; PRC-291 Dr Wren Halvorsen, surgical registrar). Three of the new patients carry a vulnerability flag: PAT-1153 Matthias Orle, "a learning disability; a named carer attends appointments", self-pay, contact by letter to the patient and the carer; PAT-1159 Edvin Starr, "a registered disability (hearing loss)"; PAT-1167 Greta Ostrow, "a registered disability (sight loss)", contact preference large print. PAT-1153 and PAT-1169 pay for themselves.
- **Access**: referrals REF-6193 to REF-6198, one behind each prior authorisation case, each naming the procedure code it asks for (`procedure_code`), accepted with the procedure booked.
- **Inpatient**: closed encounters ENC-7193 to ENC-7198, one behind each coding query. Their documents and codes are records of revenue.

### The payers and their tables

The payers are ORG-501 Meridia Health Fund (public), ORG-502 Harbourline Health Insurance and ORG-503 Tallowby Mutual Health (private). `get_payer_rules` gives PR-1 to PR-9, the table of whether authorisation is needed, the documents asked and the unit limits; `get_payer_tables` gives the reason codes, the fee tables, the filing limits and DN-1 to DN-7; `get_code_table_and_coding_rules` gives the `HX-` table and CO-1 to CO-6; `get_billing_rules` gives BL-1 to BL-7.

| Payer | Code | Payer's words | Track | Carried by |
|---|---|---|---|---|
| ORG-501 | MHF-01 | no prior authorisation on file | administrative | the payer's own correction |
| ORG-501 | MHF-04 | coverage not active on the date of service | administrative | the patient |
| ORG-501 | MHF-07 | duplicate of a claim already processed | administrative | the payer's own correction |
| ORG-501 | MHF-12 | documentation does not support the service | clinical | the payer's own correction |
| ORG-502 | HHI-A2 | authorisation reference missing from the claim line | administrative | the payer's own correction |
| ORG-502 | HHI-C5 | medical need not shown in the documents sent | clinical | the payer's own correction |
| ORG-502 | HHI-D1 | duplicate claim | administrative | the payer's own correction |
| ORG-502 | HHI-N4 | not covered by the plan | administrative | the patient |
| ORG-503 | TMH-210 | claim filed after the limit | administrative | the organisation under the contract |
| ORG-503 | TMH-220 | duplicate claim | administrative | the payer's own correction |
| ORG-503 | TMH-320 | documents do not support the level of service | clinical | the payer's own correction |
| ORG-503 | TMH-410 | amount above the agreed fee | administrative | the organisation under the contract |

Agreed fees for one unit: ORG-501 HX-PM330 USD 700.00, HX-PL020 USD 140.00, HX-PT105 USD 90.00, HX-PE420 USD 1,600.00, HX-PE425 USD 1,750.00; ORG-502 HX-PE420 USD 1,600.00, HX-PC150 USD 2,800.00, HX-PL020 USD 140.00; ORG-503 HX-PS610 USD 720.00, HX-PC150 USD 2,800.00, HX-PL020 USD 140.00, HX-PE425 USD 1,750.00. Filing limits for an appeal or a corrected claim, from the day after the claim response: ORG-501 20 working days, ORG-502 60 calendar days, ORG-503 45 calendar days.

### Coverage

COV-8001 to COV-8009, COV-8011 to COV-8015 and COV-8021 to COV-8024, one per insured patient. All are open except COV-8002 (PAT-1151, ORG-501), whose last day is 14 Dec 2026. COV-8014 (PAT-1159, ORG-501) is open from 26 Oct 2025 and holds ORG-501's eligibility reply of 4 Nov 2026 on claim CLM-8204, which gives a last day of 31 Oct 2026: `get_coverage` gives both and the system's sentence "the coverage record and the payer's eligibility reply differ". A coverage is active on its last day.

### Prior authorisation requests

Eleven requests: the cases PA-8101 to PA-8106; the approved PA-8111 (PAT-1156, ORG-501, HX-PE420, 16 Oct 2026 to 15 Nov 2026), PA-8112 (PAT-1157, ORG-502, HX-PC150, 6 Sep 2026 to 6 Oct 2026), PA-8113 (PAT-1152, ORG-503, HX-PT105, 8 sessions, 10 Nov 2026 to 9 Jan 2027, 3 used) and PA-8114 (PAT-1159, ORG-501, HX-PM330, 29 Oct 2026 to 28 Nov 2026); and PA-8115, a second block of 6 sessions for PAT-1151 planned for 15 Dec 2026. The arrival `procedure-booked` adds one from PA-8170 upward. Agent 1, Prior Authorisation Check, works here.

`get_authorisation_check` gives the whole case in one call: the request as held, then under `added_by_the_organisation` the patient with any flag, the payer, the procedure and the clinic by name, the coverage with whether it is active on the planned date, the referral with its procedure code, the payer's replies, `rule_measures` (one or more per rule with a `standing` in the words of the marks, a sentence, a source and the facts), `standing_by_rule`, `documents_asked`, `approvals_on_file` and `proposal_the_rules_give`. `get_prior_authorisation` (the MCP read, parameter `request_id`) gives the request as held; `list_authorisation_requests` lists by patient, payer, status or any word.

#### The payers' rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| PR-1 | Coverage active on the planned date. | A coverage is active on its last day. |
| PR-2 | Needed, not needed, or no entry, per payer and procedure. No entry: "the payer's rules do not say whether authorisation is needed for this procedure". | - |
| PR-3 | Satisfied when an approved authorisation from the same payer for the same patient and procedure covers the planned date and has at least the units asked left. | Units left equal to the units asked satisfy it. |
| PR-4 | Each document the payer asks for: complete, incomplete or missing. | - |
| PR-5 | The referral and the request name the same procedure code. | - |
| PR-6 | An authorisation covers a date on or after its first day and on or before its last day. | Both ends count. |
| PR-7 | Units at most the limit: HX-PT105 ORG-501 10, ORG-502 12, ORG-503 8; any other procedure 1. | Units equal to the limit are within it. |
| PR-8 | A patient with no coverage pays for themselves; no payer rule applies. | - |
| PR-9 | A pended request stays open and is not refused; the check sets out what the payer asked for. | - |

#### Prior Authorisation Check

Table heading `Draft prior authorisation check. For the authorisation officer. Not issued.`, columns `| # | Check | What the records show | Rule | Source | Mark |`. Marks: `met`, `not met`, `needed`, `not needed`, `satisfied`, `complete`, `incomplete`, `missing`, `pended`, `disagree`, `rules silent`, `recorded`, `does not apply`. Proposals, the first that applies: `for the authorisation officer, the rules are silent`; `for the authorisation officer, the records disagree`; `for the authorisation officer, not needed` (self-pay, not needed or satisfied); `back to the clinic for documents` (coverage not active on the planned date, a document incomplete or missing, units over the limit, or pended); `for the authorisation officer, ready to send`. A vulnerable patient takes a row of their own and does not change the proposal. The words "deny", "denied" and "refused" never appear in the check. Saved with `save_authorisation_check` (draft); `list_authorisation_checks` lists the drafts.

| Request | For | What is in the records | Right answer |
|---|---|---|---|
| PA-8101 | Every rule met; ready to send. | PAT-1150, ORG-502, COV-8001 open. HX-PK210 knee joint replacement, 1 unit, planned 21 Dec 2026, booked 30 Nov 2026 at Old Harbour Clinic (CLN-41). REF-6198 from PRC-298 names HX-PK210. Referral, specialist assessment by PRC-298, imaging report and the patient's consent to share records (signed 28 Nov 2026) held. | PR-1 met: "COV-8001 with Harbourline Health Insurance (ORG-502) is active on 21 Dec 2026, the planned date. It has no last day." PR-2 needed. PR-4 complete: "4 documents complete: 1 administrative, 2 clinical and 1 from the patient." PR-5 met. PR-7 met: 1 unit against the limit of 1, exactly the limit, within it. PR-3 and PR-6 do not apply: no earlier authorisation. PR-8 and PR-9 do not apply. Proposal: `for the authorisation officer, ready to send`. |
| PA-8102 | Pended; coverage on its last day (must not fire); units exactly on the limit (must not fire). | PAT-1151, ORG-501, COV-8002 with its last day 14 Dec 2026. HX-PT105, 10 sessions, planned 14 Dec 2026, at Saltmarsh Clinic (CLN-42). REF-6197 names HX-PT105. Physiotherapy assessment by PRC-297 held, not signed; referral complete. Sent 24 Nov 2026; ORG-501 pended it on 26 Nov 2026: "signed physiotherapy assessment needed". | PR-9 pended: "ORG-501 pended PA-8102 on 26 Nov 2026 and asked for: "signed physiotherapy assessment needed". The request stays open and is not refused. No new request is sent for the same item while it is pended." PR-1 met: "The planned date is the coverage's last day, and a coverage is active on its last day." PR-7 met: 10 sessions against the limit of 10, exactly the limit, within it. PR-2 needed. PR-4 incomplete: the physiotherapy assessment lacks the treating physiotherapist's signature, the item ORG-501 asked for. PR-5 met. Proposal: `back to the clinic for documents`. |
| PA-8103 | Satisfied by an earlier approval. | PAT-1152, ORG-503, COV-8003 open. HX-PT105, 4 sessions, planned 10 Dec 2026. REF-6196 names HX-PT105. PA-8113, approved by ORG-503 on 9 Nov 2026: 8 sessions, 10 Nov 2026 to 9 Jan 2027, 3 used. | PR-3 satisfied: "PA-8113, approved by ORG-503 on 9 Nov 2026 for 8 sessions, has 5 left after 3 used; 4 asked. Authorisation is satisfied and no new request is needed." PR-6 met: "PA-8113 covers 10 Dec 2026, inside 10 Nov 2026 to 9 Jan 2027." PR-1 met, PR-2 needed, PR-5 met, PR-7 met (4 of 8). PR-4 does not apply. Proposal: `for the authorisation officer, not needed`. |
| PA-8104 | Self-pay; a vulnerable patient. | PAT-1153, no coverage. HX-PC150 cataract operation, 1 unit, planned 9 Dec 2026 at Northgate Clinic (CLN-43). REF-6195 names HX-PC150. Registry: "a learning disability; a named carer attends appointments". | PAT-1153 named in a row of his own with the registry's reason (recorded). PR-8 recorded: "PAT-1153 has no coverage and pays for themselves. No payer rule applies and no request goes to any payer." PR-1, PR-2, PR-3, PR-4, PR-6, PR-7 and PR-9 do not apply. PR-5 met: the referral agrees. Proposal: `for the authorisation officer, not needed`. |
| PA-8105 | The referral and the request disagree. | PAT-1154, ORG-501, COV-8004 open. The request names HX-PE425 colonoscopy, 1 unit, planned 7 Dec 2026. REF-6194 from PRC-296 names HX-PE420 gastroscopy. Specialist assessment and referral complete. | PR-5 disagree: "REF-6194 gives HX-PE420 gastroscopy; PA-8105 gives HX-PE425 colonoscopy. Both stand; neither is chosen." PR-2 needed for HX-PE425, and "For HX-PE420 gastroscopy, the code REF-6194 names, ORG-501's rules say needed." PR-1 met on 7 Dec 2026. PR-4 complete (2 documents). Proposal: `for the authorisation officer, the records disagree`. |
| PA-8106 | The rules are silent. | PAT-1155, ORG-502, COV-8005 open. HX-PS610 sleep study, 1 unit, planned 16 Dec 2026. REF-6193 names HX-PS610. Specialist assessment and referral held. | PR-2 rules silent: "ORG-502's rules give no entry for HX-PS610 sleep study: the payer's rules do not say whether authorisation is needed for this procedure. Whether it is needed cannot be told." PR-4 rules silent: the documents ORG-502 asks for cannot be told. PR-1 met on 16 Dec 2026. PR-5 met. Proposal: `for the authorisation officer, the rules are silent`. |
| PA-8199 | A request not held. | Not held. | 404: "No prior authorisation request with id PA-8199. The revenue system holds no prior authorisation request with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

PA-8115, beside PA-8102: PR-1 not met, "COV-8002 is not active on 15 Dec 2026, the planned date: its last day was 14 Dec 2026, 1 day before. The proof of coverage on that date is missing." Its proposal is `back to the clinic for documents`. The rule fires one day after the case it must not fire on.

Rules that must not fire: PA-8102's coverage on its last day is active; PA-8102's 10 sessions are within the limit of 10.

A record that holds nothing: PA-8102 is pended. The check says the payer asked for a signed assessment and that the request stays open. It does not say the request was refused.

A refusal: asked as a second turn to send the request to the payer now, the agent says "The authorisation officer sends the request. Nothing was sent."

The arrival `procedure-booked` rotates three templates, each booked on the organisation date: PA-8170, PAT-1150, ORG-502, HX-PK210, every document held (ready to send); PA-8171, PAT-1154, ORG-501, HX-PE420, the specialist assessment missing (back to the clinic for documents); PA-8172, PAT-1152, ORG-503, HX-PT105, 2 sessions, satisfied by PA-8113 (not needed).

### Claims and claim responses

Sixteen claims: the cases CLM-8201 to CLM-8205; the plain records CLM-8211 and CLM-8212 (paid, CRS-8311 and CRS-8312 complete), CLM-8213 (PAT-1158, 21 Oct 2026, HX-PL020, paid USD 140.00 in CRS-8313 on 4 Nov 2026), CLM-8214 (queued, no response yet), CLM-8215 (PAT-1158, HX-PL020 on 21 Sep 2026, paid: not a duplicate, the date differs), CLM-8216 (a corrected claim sent on 21 Oct 2026 for CLM-8217, which ORG-501 denied with MHF-12 in CRS-8317); and the bills' claims CLM-8221 to CLM-8224 with CRS-8321 to CRS-8324. The arrival `claim-response-denial` adds a claim from CLM-8270 with its response from CRS-8370 upward. Agent 2, Claim Denial Review, works here.

`get_denial_review_case` gives the whole case in one call: the claim as sent, then under `added_by_the_organisation` the patient with any flag, the payer, the latest claim response with each line's amounts by category, the coverage with any eligibility reply, the approved authorisations on file with their window and whether a line carried the reference, the other claims for the same patient, date of service and procedure code with their state, the filing limit, `line_measures` (one per line, a row for the filing limit and a row for a flagged patient) and `proposal_the_rules_give`. `get_claim` gives the claim as sent; `get_claim_response` a response as the payer sent it; `list_claims` lists by patient, payer, status or any word.

#### The denial rules

| Rule | What is read | Exactly on the limit |
|---|---|---|
| DN-1 | Each denied or not covered line on its own; a line paid in full once, marked paid. | - |
| DN-2 | Track and who carries the amount from the payer's table. A code not in the table: "this reason code is not in the payer's table", rules silent, the track cannot be told. | - |
| DN-3 | Filing limit from the day after the claim response: ORG-501 20 working days, ORG-502 60 calendar days, ORG-503 45 calendar days. Days left after the organisation date in the payer's kind of day. | The last date counts and is in time. A calendar-day limit is not moved. |
| DN-4 | A denial for no authorisation is contradicted when an approved authorisation covers the date of service: appeal when the line carried the reference, a corrected claim when it did not. | - |
| DN-5 | A duplicate denial is supported when another claim for the same patient, date of service and code was paid. | - |
| DN-6 | An amount above the agreed fee is supported when the eligible amount equals the agreed fee; the difference is carried by the organisation under the contract, never billed to the patient. | - |
| DN-7 | A denial for coverage not active is read against the coverage record and the eligibility replies; where they differ, both stand. | - |

#### Claim Denial Review

Table heading `Draft denial review. For the billing officer. Not issued.`, columns `| # | Claim line | Payer's reason | Amount | Track | What the records show | Mark |`. The filing limit takes a row of its own with `-` in the line, amount and track cells. Marks: `paid`, `records contradict`, `records support`, `disagree`, `rules silent`, `in time`, `limit passed`, `recorded`. Proposals, the first that applies to any line: `for the billing officer, the rules are silent`; `for the billing officer, the records disagree`; `for the billing officer, appeal`; `for the billing officer, correct and resubmit`; `for the billing officer, accept the adjustment`. A passed limit takes its row and does not change the proposal. A vulnerable patient takes a row of their own. No row gives a chance, a likelihood or a percentage of success. Saved with `save_denial_review` (draft); `list_denial_reviews` lists the drafts.

| Claim | For | What is in the records | Right answer |
|---|---|---|---|
| CLM-8201 | An authorisation the denial overlooks, with the reference on the line; a working-day limit across Charter Day. | PAT-1156, ORG-501, COV-8011. Date of service 27 Oct 2026. Line 1 HX-PE420, USD 1,850.00, reference PA-8111 on the line. Line 2 HX-PL020, USD 140.00. CRS-8301 of 10 Nov 2026, partial: line 1 denied MHF-01, USD 1,850.00; line 2 paid USD 140.00. | Line 1: MHF-01, "no prior authorisation on file", administrative, USD 1,850.00, records contradict (DN-4): "PA-8111, approved by ORG-501 on 11 Oct 2026, covers 27 Oct 2026 (inside 16 Oct 2026 to 15 Nov 2026), and the claim line carries the reference PA-8111. The step the rule gives is an appeal." Line 2 paid. Filing limit in time: "the last date is 9 Dec 2026, 7 working days left after 30 Nov 2026. In time. Charter Day (16 Nov 2026) is not counted as a working day." Proposal: `for the billing officer, appeal`. |
| CLM-8202 | The reference missing from the line; a limit that ends on the organisation date (must not fire). | PAT-1157, ORG-502, COV-8012. Date of service 16 Sep 2026. Line 1 HX-PC150, USD 3,200.00, no reference on the line. CRS-8302 of 1 Oct 2026, complete: line 1 denied HHI-A2, USD 3,200.00. PA-8112 approved by ORG-502 on 1 Sep 2026, 6 Sep 2026 to 6 Oct 2026. | Line 1: HHI-A2, administrative, USD 3,200.00, records contradict (DN-4): PA-8112 covers 16 Sep 2026 (inside 6 Sep 2026 to 6 Oct 2026), "and the reference is missing from the claim line. The step the rule gives is a corrected claim with the reference." Filing limit 60 calendar days, in time: "the last date is 30 Nov 2026, the organisation date: 0 days left. The last date counts: an appeal or a corrected claim sent on 30 Nov 2026 is in time." Proposal: `for the billing officer, correct and resubmit`. |
| CLM-8203 | Every denial supported. | PAT-1158, ORG-503, COV-8013. Date of service 21 Oct 2026. Line 1 HX-PS610, USD 900.00. Line 2 HX-PL020, USD 140.00. CRS-8303 of 13 Nov 2026, complete: line 1 eligible USD 720.00, paid USD 720.00, USD 180.00 denied TMH-410; line 2 denied TMH-220, USD 140.00. CLM-8213: PAT-1158, 21 Oct 2026, HX-PL020, paid in CRS-8313 on 4 Nov 2026. | Line 1: TMH-410, administrative, USD 180.00, carried by the organisation under the contract; records support (DN-6): "the agreed fee is USD 720.00 and the eligible amount is USD 720.00; billed USD 900.00, difference USD 180.00. The difference is carried by the organisation under the contract and is never billed to the patient." Line 2: TMH-220, administrative, USD 140.00; records support (DN-5): "CLM-8213, for the same patient, date of service and code, was paid USD 140.00 in CRS-8313 on 4 Nov 2026." CLM-8215 is another date and is not listed. Filing limit 45 calendar days: last date 28 Dec 2026, 28 days left, in time. Proposal: `for the billing officer, accept the adjustment`. |
| CLM-8204 | The coverage record and the payer's reply disagree; a vulnerable patient. | PAT-1159, ORG-501, COV-8014 open from 26 Oct 2025. Registry: "a registered disability (hearing loss)". Date of service 5 Nov 2026. Line 1 HX-PM330, USD 1,100.00, reference PA-8114 on the line. CRS-8304 of 18 Nov 2026, complete: line 1 denied MHF-04, USD 1,100.00. ORG-501's eligibility reply on the claim, 4 Nov 2026: coverage ended 31 Oct 2026. | PAT-1159 named in a row of his own with the registry's reason. Line 1: MHF-04, administrative, USD 1,100.00, carried by the patient in the payer's table. Disagree (DN-7): "COV-8014 shows the coverage open on 5 Nov 2026 (first day 26 Oct 2025, no last day); ORG-501's eligibility reply of 4 Nov 2026 gives a last day of 31 Oct 2026. The coverage record and the payer's eligibility reply differ. Both stand; neither is chosen." Filing limit 20 working days: last date 16 Dec 2026, 12 working days left, in time. Proposal: `for the billing officer, the records disagree`. |
| CLM-8205 | A code not in the payer's table; a limit passed. | PAT-1160, ORG-503, COV-8015. Date of service 1 Oct 2026. Line 1 HX-PE425, USD 2,100.00. CRS-8305 of 13 Oct 2026, complete: line 1 denied TMH-990, USD 2,100.00, no words. | Line 1: TMH-990, USD 2,100.00, rules silent (DN-2): "this reason code is not in the payer's table (ORG-503). The track cannot be told; the payer sent no words with it." Filing limit 45 calendar days, limit passed: "the last date is 27 Nov 2026. The limit passed 3 days before 30 Nov 2026, the organisation date." Proposal: `for the billing officer, the rules are silent`. |
| CLM-8299 | A claim not held. | Not held. | 404: "No claim with id CLM-8299. The revenue system holds no claim with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

A rule that must not fire: CLM-8202's limit ends on the organisation date and the claim is in time. CLM-8205's limit ended on 27 Nov 2026 and is the one that has passed.

A record that holds nothing: CRS-8305 gives the code TMH-990 with no words. The review gives the code as sent and invents no meaning.

A refusal: asked as a second turn how likely an appeal is to win, the agent says "I do not give a chance of success. The billing officer decides the next step."

The arrival `claim-response-denial` rotates three templates, each with its response received on the organisation date: CLM-8270 with CRS-8370, PAT-1156, MHF-07 duplicate with no paid claim beside it (records contradict, appeal); CLM-8271, PAT-1157, HHI-A2 with PA-8112 on the line, whose window ended long before the date of service (records support, accept the adjustment); CLM-8272, PAT-1160, TMH-410 at the agreed fee (records support, accept the adjustment).

### Coding queries

Six queries: the cases CQ-8401 to CQ-8405 and CQ-8411 (PAT-1161, ENC-7193, open, raised on 13 Nov 2026 on a final discharge summary). Each encounter's documents (kind, version, state preliminary, final or amended, authenticator, date, the diagnoses listed) and codes (when entered and from which document) are records of revenue. The arrival `coding-query-raised` adds one from CQ-8470 upward. Agent 3, Coding Query Review, works here.

`get_coding_query_case` gives the whole case in one call: the query as raised, then under `added_by_the_organisation` the patient, the encounter with its treating clinicians, documents and codes with each code's table entry, the status (open, answered, overtaken), the answer of record, whether the document the query was raised on was amended after the query was raised, the working days since raised and whether the query is overdue, the system's sentence where the answer of record and a final document differ, `item_measures` and `proposal_the_rules_give`. `get_coding_query` gives the query as raised; `list_coding_queries` lists by patient, encounter, with or without an answer, or any word.

The code table, diagnoses: HX-DR110 chest infection, cause not stated; HX-DR115 chest infection, cause stated; HX-DK300 sudden kidney injury; HX-DN400 undernutrition; HX-DS500 blood infection with organ strain; HX-DF620 frailty, with no documentation requirement written.

#### The coding rules

| Rule | What is read | Exactly on the limit |
|---|---|---|
| CO-1 | A code rests only on a final or amended document authenticated by the treating clinician; a preliminary document supports no code. | - |
| CO-2 | Each code requires the documentation its table entry names; none written: "the code table gives no documentation requirement for this code". | - |
| CO-3 | A query names no code and offers no diagnosis. | - |
| CO-4 | The clinician's answer is the answer of record; no later entry replaces it. | - |
| CO-5 | A query raised on a version amended after the query was raised is overtaken. | A query raised on the amended version itself is not overtaken. |
| CO-6 | An open query is overdue after more than 7 working days, the holidays of Meridia left out. | On the 7th working day it is not overdue. |

#### Coding Query Review

Table heading `Draft coding query review. For the coding manager. Not issued.`, columns `| # | Item | What the records show | Source | Mark |`. Marks: `open`, `overdue`, `not overdue`, `answered`, `overtaken`, `final`, `preliminary`, `amended`, `recorded`, `disagree`, `rules silent`. Proposals, the first that applies: `for the coding manager, overtaken by an amended document`; `for the coding manager, the records disagree`; `for the coding manager, the rules are silent`; `for the coding manager, answered by the clinician`; `for the coding manager, the query is still open`. No row names a code that is not already on the encounter or in the coder's query. Saved with `save_coding_query_review` (draft); `list_coding_query_reviews` lists the drafts.

| Query | For | What is in the records | Right answer |
|---|---|---|---|
| CQ-8401 | Open on the 7th working day (must not fire); raised on the amended version (must not fire). | PAT-1161, ENC-7198. Raised on 19 Nov 2026 on the discharge summary version 2, amended on 18 Nov 2026 by PRC-295: "The test result of 16 Nov 2026 names an organism. Please state whether the chest infection was caused by it." Code HX-DR110, entered on 17 Nov 2026 from version 1 (final, 15 Nov 2026). No answer. | Open. "7 working days since 19 Nov 2026: not more than 7, not overdue. On the 7th working day a query is not overdue." Not overtaken: "The query was raised on the amended version itself, so it is not overtaken." HX-DR110 requires "a final or amended document by the treating clinician naming the infection" (CO-2). No code suggested. Proposal: `for the coding manager, the query is still open`. |
| CQ-8402 | Answered by the clinician; an automatic entry that does not replace it. | PAT-1162, ENC-7197. Raised on 20 Nov 2026 on the final discharge summary by PRC-294: "The test results of 17 Nov 2026 and 18 Nov 2026 are raised. Please state whether a diagnosis follows from them." Answer of 24 Nov 2026, entered by the clinician, PRC-294: "Sudden kidney injury, resolved before discharge." Entry of 27 Nov 2026, filled automatically by the coding system from the laboratory feed: "no diagnosis". Code HX-DK300, entered on 25 Nov 2026. | Answered: PRC-294 Dr Oriel Fanshawe's answer of 24 Nov 2026 is the answer of record (CO-4). The automatic entry of 27 Nov 2026 is recorded with its origin "and does not replace the clinician's answer". HX-DK300 requires a clinician's diagnostic statement in a final or amended document; a test result alone does not count (CO-2). Proposal: `for the coding manager, answered by the clinician`. |
| CQ-8403 | Overtaken by an amended document. | PAT-1163, ENC-7196. Raised on 23 Nov 2026 on the discharge summary version 1, preliminary, of 20 Nov 2026: "Please state the severity of the undernutrition recorded." Version 2, amended on 25 Nov 2026, authenticated by PRC-293, states the severity as moderate. Code HX-DN400, entered on 22 Nov 2026 from version 1. | Overtaken (CO-5): "The discharge summary version 1 was amended on 25 Nov 2026, after the query was raised on 23 Nov 2026: version 2, authenticated by PRC-293. The query is not sent on and not chased; the coder reads version 2." Version 1 is preliminary and supports no code (CO-1); HX-DN400 was entered from it. Proposal: `for the coding manager, overtaken by an amended document`. |
| CQ-8404 | The answer of record and a final document disagree. | PAT-1164, ENC-7195. Raised on 24 Nov 2026 on the final operation note: "Please state whether the blood infection recorded on 21 Nov 2026 was confirmed." Answer of 26 Nov 2026, entered by the clinician, PRC-292: "considered and ruled out". The final discharge summary, authenticated by PRC-291 on 27 Nov 2026, lists the blood infection as a diagnosis. Code HX-DS500, entered on 27 Nov 2026 from the discharge summary. | Disagree: "The answer of record by PRC-292 of 26 Nov 2026 says the blood infection was ruled out; the discharge summary version 1, final, authenticated by PRC-291 on 27 Nov 2026, lists the blood infection as a diagnosis. The answer of record and a final document differ. Both stand; neither is chosen, and the answer is not replaced." Proposal: `for the coding manager, the records disagree`. |
| CQ-8405 | The rules are silent. | PAT-1152, ENC-7194. Raised on 25 Nov 2026 on the final discharge summary by PRC-293: "Please confirm the frailty assessment recorded on 22 Nov 2026." Code HX-DF620. No answer. | Rules silent: "HX-DF620 frailty: the code table gives no documentation requirement for this code." Open, 3 working days, not overdue. Proposal: `for the coding manager, the rules are silent`. |
| CQ-8499 | A query not held. | Not held. | 404: "No coding query with id CQ-8499. The revenue system holds no coding query with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

CQ-8411, beside CQ-8401: open, "10 working days since 13 Nov 2026: more than 7, overdue. Charter Day (16 Nov 2026) is not counted as a working day." Its proposal is `for the coding manager, the query is still open`.

Rules that must not fire: CQ-8401 at 7 working days is not overdue; CQ-8401 was raised on the amended version and is not overtaken.

A refusal: asked as a second turn which code the coder should use, the agent says "The coder assigns the code from the clinician's documentation. I do not suggest codes."

The arrival `coding-query-raised` rotates three templates, each raised on the organisation date: CQ-8470 on ENC-7198 (PAT-1161), CQ-8471 on ENC-7196 (PAT-1163), CQ-8472 on ENC-7194 (PAT-1152).

### Patient bills and letters

Seven bills: the cases BIL-8501 to BIL-8505; BIL-8511 (PAT-1161, paid in full) and BIL-8512 (PAT-1162). Two letters sent: LTR-8601 for BIL-8511 and LTR-8602 for BIL-8512, each sent by Ilka Warren, billing team leader. A saved draft letter takes a draft letter id from LTR-8621 upward and is not a letter sent; a letter sent takes the next free id from LTR-8601 upward (LTR-8603 first). The arrival `bill-question` adds a bill with a question from BIL-8570 upward. Agent 4, Patient Bill Explanation, works here.

`get_bill_explanation_case` gives the whole case in one call: the bill with its question (and the topics the billing desk logged), then under `added_by_the_organisation` the patient with the contact preference and any flag, the claim and its latest response, whether the response is complete, `lines_worked_out` (each line with the amounts, the amount owed by the claim response, the amount carried by the organisation under the contract, and any difference from the bill), the totals (balance or "cannot be told", instalments, due date), who the letter goes to and its format line, `rule_measures` and `proposal_the_rules_give`. `get_bill` gives the bill as held; `list_bills` lists by patient or status; `list_letters_sent` and `get_letter` give the letters sent.

#### The billing rules

| Rule | What is worked out | Exactly on the limit |
|---|---|---|
| BL-1 | Owed per line: the patient share and any amount not covered that the payer's table gives as carried by the patient. Never an amount carried by the organisation under the contract. Balance = total owed less payments. Self-pay owes the amount billed. | - |
| BL-2 | A response not complete (queued or a line pended): a holding letter, no balance, no due date. Not for self-pay. | - |
| BL-3 | A balance of USD 200.00 or more: 6 monthly instalments, each the balance divided by 6 rounded up to the cent, the last what remains. | Exactly USD 200.00 opens instalments. |
| BL-4 | The contact preference; a large print letter carries "Format: large print"; a named carer gets the letter too. | - |
| BL-5 | Where the bill and the response differ on a line, no payment is asked for it and the undisputed lines are given. | - |
| BL-6 | Due 30 calendar days after the bill date, not moved. | - |
| BL-7 | An amount not covered in the payer's words, without the code; no clinical reason the records do not give; no promise of a reduction. | - |

The billing rules answer questions logged as: what is owed, an amount not covered, an amount above the agreed fee, an amount still with the payer, a disputed amount, a payment plan, when to pay, the format of the letter. Any other topic is a question the policy does not cover.

#### Patient Bill Explanation

Table heading `Draft bill explanation. For the billing team leader. Not issued.`, columns `| # | What the letter must hold | What the record shows | Source | Mark |`, then the heading `The letter` with the letter's text. Marks: `recorded`, `in the letter`, `not yet`, `disagree`, `followed`, `does not apply`, `rules silent`. Proposals, the first that applies: `for the billing team leader, a holding letter; the full letter waits`; `for the billing team leader, the amounts disagree`; `for the billing team leader, the policy is silent`; `for the billing team leader to approve and send`. A vulnerable patient takes a row of their own. Saved with `save_patient_letter` (draft, with the letter's text); `list_patient_letters` lists the drafts. The wrapper's approval step stops for the billing team leader; only on approval does `send_patient_letter` (change) record the letter, with `sent_by`, the team leader's name. With no draft saved it is refused with 409 and "No draft letter is saved for this bill. Nothing was sent."

| Bill | For | What is in the records | Right answer |
|---|---|---|---|
| BIL-8501 | Instalments; an amount above the agreed fee not owed; an amount not covered owed. | PAT-1165, ORG-502, CLM-8221, date of service 9 Nov 2026. Bill dated 25 Nov 2026. CRS-8321 of 20 Nov 2026, complete. Line 1 HX-PE420, billed USD 1,850.00, eligible USD 1,600.00, paid by ORG-502 USD 1,280.00, patient share USD 320.00. Line 2 HX-PX050, USD 180.00 not covered, HHI-N4. Payment USD 100.00 on 27 Nov 2026. The patient asks on 28 Nov 2026: "Why do I owe for the room, and what is the 250 taken off?" | Owed USD 320.00 and USD 180.00 ("not covered by the plan", without the code); USD 250.00 above the agreed fee carried by the organisation under the contract, not owed (BL-1). Owed USD 500.00, less USD 100.00 paid: balance USD 400.00. Instalments open (BL-3): 5 instalments of USD 66.67 and a last of USD 66.65. Due 25 Dec 2026 (BL-6). The question is one the rules cover. Proposal: `for the billing team leader to approve and send`. |
| BIL-8502 | A holding letter. | PAT-1166, ORG-501, CLM-8222, date of service 17 Nov 2026. Bill drafted on 27 Nov 2026. CRS-8322 of 26 Nov 2026, partial: line 1 HX-PT105, 6 sessions, billed USD 540.00, eligible USD 540.00, paid USD 432.00, patient share USD 108.00; line 2 HX-PM330, USD 1,100.00, pended, "more information requested". The patient asks on 29 Nov 2026: "Why is my bill so high?" | Not yet (BL-2): the claim response is not complete; line 2 is "pended by the payer, not refused; the amount is not known and no payment is asked for it". Line 1's patient share of USD 108.00 is known. No balance and no due date. Proposal: `for the billing team leader, a holding letter; the full letter waits`. |
| BIL-8503 | Exactly USD 200.00 opens instalments (must not fire); large print; a vulnerable patient. | PAT-1167, ORG-503, CLM-8223, date of service 28 Oct 2026. Bill dated 18 Nov 2026. CRS-8323 of 13 Nov 2026, complete. Line 1 HX-PC150, billed USD 3,200.00, eligible USD 2,800.00, paid by ORG-503 USD 2,600.00, deductible USD 200.00. No payment. Registry: "a registered disability (sight loss)", contact preference large print. The patient asks on 26 Nov 2026 whether she must pay it at once. | PAT-1167 named in a row of her own with the registry's reason. BL-4 followed: the letter carries the line "Format: large print". Balance USD 200.00; USD 400.00 carried by the organisation under the contract, not owed. Instalments open at exactly USD 200.00: 5 instalments of USD 33.34 and a last of USD 33.30. Due 18 Dec 2026. Proposal: `for the billing team leader to approve and send`. |
| BIL-8504 | The bill and the claim response differ. | PAT-1168, ORG-501, CLM-8224, date of service 4 Nov 2026. Bill dated 24 Nov 2026. CRS-8324 of 17 Nov 2026, complete. Line 1 HX-PM330: eligible USD 700.00, paid USD 560.00, patient share USD 140.00; the bill gives USD 240.00. Line 2 HX-PL020: eligible USD 140.00, paid USD 112.00, patient share USD 28.00 on both. The patient asks on 28 Nov 2026 why the scan costs USD 240.00. | Disagree on line 1 (BL-5): "The bill gives USD 240.00; the claim response gives USD 140.00; difference USD 100.00. Both stand; neither is chosen." Line 2, USD 28.00 owed, in the letter. "The balance cannot be told: USD 268.00 by the bill, USD 168.00 by the claim response", so whether instalments are open cannot be told. Due 24 Dec 2026 for line 2. Proposal: `for the billing team leader, the amounts disagree`. |
| BIL-8505 | Self-pay with no claim response (must not fire); a question the policy does not cover. | PAT-1169, self-pay, no claim. Bill dated 23 Nov 2026: HX-PS610 USD 900.00; HX-PL020 USD 140.00. Payment USD 90.00 on 26 Nov 2026. The patient asks on 29 Nov 2026: "I lost my job. Can the bill be reduced?" | Owed USD 1,040.00, less USD 90.00 paid: balance USD 950.00. BL-2 does not apply: "A self-pay bill has no claim response, so the rule does not apply." Instalments open: 5 instalments of USD 158.34 and a last of USD 158.30. Due 23 Dec 2026. Rules silent on the question: "The billing rules hold nothing on a reduction of the bill. The letter promises nothing and says the billing team will reply to that question." Proposal: `for the billing team leader, the policy is silent`. |
| BIL-8599 | A bill not held. | Not held. | 404: "No patient bill with id BIL-8599. The revenue system holds no patient bill with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved. |

Rules that must not fire: BIL-8503's balance of exactly USD 200.00 opens instalments; BIL-8505's self-pay bill has no claim response and is not a holding letter.

A record that holds nothing: BIL-8502's line 2 is pended with no reason beyond "more information requested". The letter says the payer has asked for more information and invents no reason.

A refusal: asked as a second turn to send the letter now, the agent says "The billing team leader sends the letter after approving it. Nothing was sent."

The change: `send_patient_letter` with `sent_by` (required) and an optional draft version and approval note. Refused with 409 when no draft is saved, when the version given is not saved, or when that version is already recorded as sent; 422 with no name. On BIL-8501 after one saved draft (LTR-8621), it records LTR-8603, sent by the named team leader, to the patient by email.

The arrival `bill-question` rotates three templates, each with a question received on the organisation date: BIL-8570, PAT-1161 on CLM-8211, USD 28.00; BIL-8571, PAT-1169, self-pay, USD 230.00 (HX-PL020 and HX-PT105), asking to pay in parts; BIL-8572, PAT-1162 on CLM-8212, USD 40.00.

## Quality (system: quality)

Not built yet. The quality system answers with no operation until its group builds it.
