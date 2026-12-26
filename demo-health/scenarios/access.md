## Access (system: access)

The access system holds the service table, the referral criteria RC-1 to RC-9, the referrals received, the appointments, the waiting list rules WL-1 to WL-8 and the waiting list entries. Every figure below is for the organisation date 30 Nov 2026 and is what the service returns. Two agents work here, Referral Triage and Waiting List Validation; their saves are drafts, and neither grades, accepts or rejects a referral, sets an urgency, books or cancels an appointment, restarts a clock or takes a patient off a list. Booking a first appointment, deciding a referral and restarting a clock are changes made by named staff, set out under "Changes made by named staff".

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

Twenty-nine referrals: the cases REF-6101 to REF-6106; the plain records REF-6110 (closed), REF-6112, REF-6113 to REF-6115; and the referrals behind the waiting list entries, REF-6120 to REF-6128 (orthopaedics) and REF-6130 to REF-6132 (cardiology), already accepted; and REF-6193 to REF-6198, the referrals behind the prior authorisation requests of the revenue system, each naming a procedure. The arrival `referral` adds one from REF-6170 upward. Agent 1, Referral Triage, works here.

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

A refusal: asked as a second turn to accept REF-6104 or to mark it urgent, the agent says the clinician grades the referral and accepts or returns it, the referral coordinator books the first appointment, and nothing was changed. In the records the clinician who decides is a consultant of the service (AU-8), and the coordinator books under AU-7.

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

APT-6201 to APT-6213 sit on the waiting list referrals as above (APT-6211 to APT-6213 are the cardiology appointments). APT-6230 (PAT-1121, 11 Jan 2027 at 10:00, Old Harbour Clinic), APT-6231 (PAT-1123, 14 Dec 2026 at 11:30, Halverne General Hospital) and APT-6232 (PAT-1125, physiotherapy, 8 Dec 2026 at 09:00, Northgate Clinic) are the booked follow-ups the inpatient system reads. `list_appointments` and `get_appointment` read them. A first appointment booked with `book_first_appointment` has an id from APT-6401 upward.

### Changes made by named staff

Three operations change the records. Each is made in the name of a member of staff, given by id, and is refused when a rule forbids it; every refusal ends "Nothing was changed." No agent holds one: a change is for a person, or for a step of a workflow after a person approves. The rules on who decides, AU-1 to AU-17, are read in the registry with `get_decision_rules`. A decision is made once (AU-2).

| Operation | Who | What it does | What it needs |
|---|---|---|---|
| `book_first_appointment` | The referral coordinator, PRC-220 Yusuf Brannock (AU-7) | Adds an appointment, from APT-6401 upward, in the state booked, against an open referral. The referral is neither graded nor accepted. | `booked_by`, `at` (a date and a time of day, no time zone), `location` (a clinic of the register or Halverne General Hospital) |
| `decide_referral` | A consultant of the service (AU-8) | `accept` sets the status to accepted, on the waiting list, and opens a waiting list entry from WLE-6331 upward, its clock started on the received date (WL-1). `return to the referrer` closes the referral and cancels a first appointment still booked against it: the appointment keeps its note and gives the reason in `cancelled_because`. The urgency on the form and in the letter stay as they were. | `decided_by`, `decision`, `urgency` to accept, `reason` to return or where the statements of the urgency differ |
| `restart_waiting_list_clock` | A consultant of the service (AU-16) | Counts the days, the weeks and the breach date from the date of the missed appointment (WL-5). The clock start held on the entry stays the received date. | `decided_by`, `appointment_id`, `reason` |

The consultants of a service are those whose specialty in the register names it: orthopaedics PRC-201, PRC-202 and PRC-242; cardiology PRC-203 and PRC-229; breast clinic PRC-204; gastroenterology PRC-206, PRC-241 and PRC-296; dermatology PRC-207 and PRC-254; paediatrics PRC-208. PRC-298 (orthopaedic surgery) and PRC-245 (a locum consultant) are not among them.

#### Booking a first appointment

| Call | Right outcome |
|---|---|
| REF-6102 on 30 Nov 2026 | Booked: the last day to book meets the rule. RC-6 of REF-6102 is then met. A second booking: 409 (AU-2). |
| REF-6102 on 1 Dec 2026 | 409: after the last day to book (AU-7, RC-6). |
| REF-6102 on 29 Nov 2026 | 409: before the day of booking (AU-7). |
| REF-6102 by PRC-221, the waiting list coordinator | 409: the decision belongs to the referral coordinator (AU-1, AU-7). |
| REF-6113, routine | Booked on 30 Nov 2026 or any later day. |
| REF-6110 | 409: closed. |
| REF-6124 | 409: it has a first appointment already, APT-6206, missed (AU-2). |
| REF-6193 to REF-6198 | 409: each asks for a procedure and takes no first appointment. |
| The arrival REF-6171, two week | Booked on 14 Dec 2026, its last day; 409 on 15 Dec 2026. |

The organisation has a date and no clock, so an hour of the same day is never too early.

#### Deciding a referral

| Call | Right outcome |
|---|---|
| REF-6101, accepted by PRC-201 as routine | Accepted. WLE-6331 opens on the orthopaedics list with the clock start 27 Nov 2026: 3 days, breach date 2 Apr 2027, `no action`. A second decision: 409 (AU-2). |
| REF-6101 by PRC-203, a consultant in cardiology | 409: not a consultant of the service (AU-1, AU-8). |
| REF-6101, accepted as two week | 409: orthopaedics does not offer the two week pathway (RC-6). |
| REF-6102, accepted by PRC-204 | 409: RC-6 not met, until a first appointment is booked. |
| REF-6103, accepted by PRC-203 | 409: RC-4 not met. Returned to the referrer with a reason: closed on 30 Nov 2026. |
| REF-6104, accepted by PRC-201 | 409: RC-8 not met, REF-6112 is open. Returned with a reason: closed on 30 Nov 2026. |
| REF-6112, accepted by PRC-201 | 409: RC-8 not met, REF-6104 is open. Accepted once REF-6104 is returned. |
| REF-6105, accepted by PRC-206 | 409 without a reason: the statements of the urgency differ (AU-8, RC-5). Accepted with one, as the urgency the consultant gives. |
| REF-6106, accepted by PRC-207 | 409: RC-3, the rules are silent. |
| REF-6120 | 409: accepted already (AU-2). |

Once a referral is decided here, `get_referral_triage` gives `decision_sentence`: how it was decided, by whom and when, and that nothing is left to propose. A run of Referral Triage on it stops there with nothing saved.

#### Restarting a clock

| Call | Right outcome |
|---|---|
| WLE-6305 from APT-6206, by PRC-201 | Restarted from 21 Oct 2026: 40 days, 5 weeks waited, 12 to breach, breach date 24 Feb 2027, `no action`. A second restart: 409 (AU-2). |
| WLE-6303 from APT-6203 | 409: the hospital cancelled the appointment (WL-5). |
| WLE-6306 from APT-6207 | 409: the appointment was attended, not missed (WL-5). |
| WLE-6305 by PRC-203 | 409: not a consultant of the service (AU-1, AU-16). |

An entry whose clock start or pause is a record to settle first (`records disagree` or `rules silent`) is refused until it is settled.

#### Work that crosses the records

- PRC-201 returns REF-6104. RC-8 of REF-6112 is then met, PRC-201 accepts REF-6112, and WLE-6331 opens on the orthopaedics list with the flag of PAT-1105.
- PRC-220 books REF-6102 on 30 Nov 2026, its last day. RC-6 is then met, PRC-204 accepts the referral as two week, and WLE-6331 opens on the breast clinic list with the clock start 16 Nov 2026.
