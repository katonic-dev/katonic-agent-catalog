# Group 1: patient access and flow

Four agents, one desk (the patient access and flow desk), three systems: `registry` (the fixed register, built in this group in `demo-health/health_demo/seed_registry.py`), `access` (referrals with the referral criteria and the service table, appointments, waiting list entries with the waiting list rules) and `inpatient` (encounters with their discharge criteria and what each record shows, beds and their state, the daily capacity snapshot with the escalation levels).

The organisation's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)` and a time with `at(today, days_ago, "HH:MM")`. A written date appears only where a rule's result is a date, and in the register's dates of birth. Waiting list weeks and the two week pathway run in calendar days; nothing in this group counts working days. The right answers below are the design in short. [SCENARIOS.md](../../demo-health/SCENARIOS.md) is the truth once the systems are built.

## The register the cases sit on

The register is fixed here, and every system reads it. Groups 2 and 3 change none of it; they add patients from PAT-1150 and from PAT-1170 upward. PAT-1199 is the patient not held.

**Organisations.** Payers: ORG-501 Meridia Health Fund (public), ORG-502 Harbourline Health Insurance, ORG-503 Tallowby Mutual Health. Referring practices: ORG-504 Quayside Family Practice, ORG-505 Ropewalk Medical Practice, ORG-506 Saltmarsh Health Centre, ORG-507 Northgate Surgery, ORG-508 Ferry Row Practice, ORG-509 Tannery Lane Medical Group, ORG-510 Lanternhill Practice, ORG-511 Marlow Reach Surgery, ORG-512 Heronsgate Practice, ORG-513 Cinder Hill Practice, ORG-514 Port Ilvane Walk-in Practice, ORG-515 Brackwater Practice. Care and transport providers: ORG-516 Harbour View Care Home, ORG-517 Ilvane Community Nursing, ORG-518 Port Ilvane Home Care Agency, ORG-519 Ilvane Patient Transport, ORG-520 Larkspur Hospice.

**Clinics.** CLN-41 Old Harbour Clinic, CLN-42 Saltmarsh Clinic, CLN-43 Northgate Clinic. Outpatient appointments are held at Halverne General Hospital or at one of the three.

**Wards and beds** (Halverne General Hospital, 130 beds). WRD-31 Kestrel Ward, acute medical admissions, 28 beds, BED-3101 to BED-3128. WRD-32 Heron Ward, medicine for older people, 24 beds, BED-3201 to BED-3224. WRD-33 Osprey Ward, surgery, 24 beds, BED-3301 to BED-3324. WRD-34 Plover Ward, orthopaedics, 20 beds, BED-3401 to BED-3420. WRD-35 Tern Ward, children's ward, 16 beds, BED-3501 to BED-3516. WRD-36 Curlew Ward, rehabilitation, 18 beds, BED-3601 to BED-3618.

**Practitioners**, each with an invented name, a role and, for a clinician, a specialty.

| Id | Name | Role | Specialty or place |
|---|---|---|---|
| PRC-201 | Dr Ansel Varro | consultant | orthopaedics |
| PRC-202 | Dr Maren Holt | consultant | orthopaedics |
| PRC-203 | Dr Teodor Brisk | consultant | cardiology |
| PRC-204 | Dr Isla Wrenfield | consultant | general surgery, breast clinic |
| PRC-205 | Dr Corvin Ash | consultant | general surgery |
| PRC-206 | Dr Liesl Drummond | consultant | gastroenterology |
| PRC-207 | Dr Pell Ostrander | consultant | dermatology |
| PRC-208 | Dr Saffi Noor | consultant | paediatrics |
| PRC-209 | Dr Hollis Grane | consultant | acute medicine |
| PRC-210 | Dr Eda Vantreck | consultant | medicine for older people |
| PRC-211 | Dr Joaquin Lorne | consultant | rehabilitation medicine |
| PRC-212 | Dr Mira Castellan | consultant | acute medicine |
| PRC-213 | Rosa Tennick | ward manager | WRD-31 Kestrel Ward |
| PRC-214 | Bram Ellery | ward manager | WRD-32 Heron Ward |
| PRC-215 | Nadia Fross | ward manager | WRD-33 Osprey Ward |
| PRC-216 | Owain Petch | ward manager | WRD-34 Plover Ward |
| PRC-217 | Cleo Abernath | ward manager | WRD-35 Tern Ward |
| PRC-218 | Idris Calloway | ward manager | WRD-36 Curlew Ward |
| PRC-219 | Thea Morland | site manager | the hospital |
| PRC-220 | Yusuf Brannock | referral coordinator | access |
| PRC-221 | Gwen Halloway | waiting list coordinator | access |
| PRC-222 | Felix Arden | discharge coordinator | inpatient |
| PRC-223 | Dr Kiri Selwyn | specialty doctor | orthopaedics |
| PRC-224 | Dr Anouk Pell | specialty doctor | general surgery |
| PRC-225 | Ines Garrow | pharmacist | pharmacy |
| PRC-226 | Lior Banet | occupational therapist | therapies |
| PRC-227 | Sabine Tarrant | physiotherapist | therapies |
| PRC-228 | Marek Dunlin | safeguarding lead | the hospital |
| PRC-229 | Dr Elodie Fenn | consultant | cardiology |
| PRC-230 | Rafe Calder | patient flow manager | the hospital |

**Patients.** Each cover runs from before 1 Jan 2026 to after 31 Dec 2027 unless the row says otherwise. "Self-pay" is a recorded choice to pay for themselves. Among PAT-1101 to PAT-1140 only the flags shown are held; groups 2 and 3 add flags on their own patients.

| Id | Name | Date of birth | Cover | Practice | Contact preference | Flag and the register's reason |
|---|---|---|---|---|---|---|
| PAT-1101 | Hester Quinlan | 4 Mar 1968 | ORG-501 | ORG-504 | text message | - |
| PAT-1102 | Amara Tolland | 19 Jun 1979 | ORG-502 | ORG-505 | phone | - |
| PAT-1103 | Gideon Farrow | 2 Feb 1957 | ORG-501 | ORG-507 | letter | - |
| PAT-1104 | Nell Ashdown | 14 Sep 1985 | ORG-501 | ORG-506 | email | - |
| PAT-1105 | Callum Reddaway | 21 Nov 2010 | ORG-501 | ORG-508 | phone, to his mother | safeguarding: "a child protection plan is in place; the named social worker is told of every appointment" |
| PAT-1106 | Wilhelmina Strake | 30 Aug 1990 | ORG-503, ended 25 Nov 2026; none after | ORG-509 | email | - |
| PAT-1107 | Percival Lunt | 11 Jan 1962 | ORG-502 | ORG-504 | letter | - |
| PAT-1108 | Sorcha Delane | 7 May 1999 | ORG-501 | ORG-510 | text message | - |
| PAT-1109 | Tobias Merrow | 23 Oct 1974 | ORG-503 | ORG-511 | phone | - |
| PAT-1110 | Marta Haverly | 12 Apr 1971 | ORG-501 | ORG-504 | text message | - |
| PAT-1111 | Osric Penwarden | 3 Dec 1959 | ORG-502 | ORG-505 | letter | - |
| PAT-1112 | Delphine Arkwright | 28 Feb 1965 | ORG-501 | ORG-506 | phone | - |
| PAT-1113 | Bastian Holloway | 9 Jul 1953 | ORG-503 | ORG-507 | letter | - |
| PAT-1114 | Ruben Fairweather | 17 Jan 1988 | ORG-501 | ORG-508 | phone, to his carer | vulnerability: "a learning disability; letters in easy read and a phone call to his carer" |
| PAT-1115 | Agnes Pellow | 5 Nov 1949 | ORG-501 | ORG-509 | letter | - |
| PAT-1116 | Kasimir Dole | 21 Mar 1980 | ORG-502 | ORG-510 | email | - |
| PAT-1117 | Fenella Royce | 30 Sep 1962 | ORG-501 | ORG-511 | text message | - |
| PAT-1118 | Hamish Tarrow | 14 Jun 1958 | self-pay | ORG-512 | email | - |
| PAT-1119 | Leontine Barr | 8 Aug 1970 | ORG-503 | ORG-513 | phone | - |
| PAT-1120 | Ottilie Fenwick | 2 Jan 1995 | ORG-501 | ORG-514 | text message | - |
| PAT-1121 | Gareth Ilsley | 26 Apr 1960 | ORG-502 | ORG-504 | phone | - |
| PAT-1122 | Winifred Galloway | 15 Mar 1942 | ORG-501 | ORG-505 | phone, to her daughter | safeguarding: "a safeguarding concern about care at home; a safeguarding plan signed off by the safeguarding lead is needed before discharge" |
| PAT-1123 | Rhodri Vance | 9 Dec 1976 | ORG-503 | ORG-506 | text message | - |
| PAT-1124 | Ambrose Kettle | 1 Jul 1951 | ORG-501 | ORG-507 | phone | - |
| PAT-1125 | Jessamy Hale | 18 Oct 1983 | ORG-502 | ORG-508 | email | - |
| PAT-1126 | Silas Brennan | 6 Feb 1966 | ORG-501 | ORG-509 | letter | - |
| PAT-1127 | Imogen Thackery | 22 Aug 1973 | ORG-502 | ORG-510 | email | - |
| PAT-1128 | Caspar Wilde | 13 May 1955 | self-pay | ORG-511 | phone | - |
| PAT-1129 | Elspeth Varga | 29 Nov 1991 | ORG-501 | ORG-512 | text message | - |
| PAT-1130 | Reginald Moss | 4 Apr 1945 | ORG-501 | ORG-513 | phone | - |
| PAT-1131 | Dorothea Pym | 19 Jan 1939 | ORG-501 | ORG-514 | phone, to her son | - |
| PAT-1132 | Lucan Ferris | 7 Mar 2015 | ORG-501 | ORG-504 | phone, to his father | - |
| PAT-1133 | Philippa Carrow | 25 Jul 1987 | ORG-502 | ORG-505 | email | - |
| PAT-1134 | Emrys Talbot | 11 Nov 1969 | ORG-503 | ORG-506 | letter | - |
| PAT-1135 | Rosalind Ashby | 3 Sep 2019 | ORG-501 | ORG-507 | phone, to her mother | - |
| PAT-1136 | Thaddeus Crane | 16 Dec 1948 | ORG-501 | ORG-508 | letter | - |
| PAT-1137 | Mirela Haddon | 8 Feb 1993 | ORG-503 | ORG-509 | text message | - |
| PAT-1138 | August Harker | 20 Jun 1961 | ORG-502 | ORG-510 | email | - |
| PAT-1139 | Saoirse Blackwood | 27 Apr 2001 | ORG-501 | ORG-511 | text message | - |
| PAT-1140 | Benedikt Rowe | 30 Oct 1978 | self-pay | ORG-512 | phone | - |

PAT-1132 to PAT-1140 are the patients the arrival templates use.

## The services and their figures

The access system holds the service table. A service has no id; the referral names it in words, and the system matches the words.

| Service | Ages | Two week pathway | Required items |
|---|---|---|---|
| orthopaedics | 16 and over | no | reason for referral; how long the symptoms have lasted; current medicines; an X-ray report of the affected joint |
| cardiology | 16 and over | no | reason for referral; current medicines; a resting ECG report; a recent blood pressure reading |
| breast clinic | 16 and over | yes | reason for referral; the date the symptom was first noticed; current medicines; for a two week referral, the two week pathway form |
| gastroenterology | 16 and over | no | reason for referral; current medicines; blood test results |
| dermatology | any age | yes | reason for referral; how long the symptoms have lasted; current medicines; for a two week referral, the two week pathway form |
| paediatrics | 0 to 15 | no | reason for referral; height and weight; the name of a parent or guardian |

## Agent 1. Referral Triage

**What it does.** Checks a referral received against the referral criteria RC-1 to RC-9 and says, criterion by criterion, what the records show, so the clinician who grades it starts from a complete picture. It never raises or lowers the urgency the referrer gave, never grades, and accepts or rejects nothing.

**Type.** Workflow, event-triggered (a referral received), also by hand. Message: "Triage referral REF-6101." Steps: work (the agent reads the referral and saves its draft); the draft waits in Work Room for the referral coordinator. No approval step.

**Reads.** One read gives the whole case (`get_referral_triage`): the referral with the service named in words, the urgency the referrer gave and any urgency written elsewhere in the referral (the form and the letter are kept apart), the received date, the referring practice and practitioner, and each item attached; the patient from the register with the date of birth, the cover and any flag with its reason; the service table's row for the service; the patient's other referrals with their service and state (open or closed); the appointments booked against the referral; and under `added_by_the_organisation` the system's measure of each criterion: whether the service is in the table, the cover in force on the received date, whether the referrer is a practice in the register, each required item held or missing, the urgency against the closed list, for a two week referral the last day to book and the days left (a negative figure is days past), the open referrals for the same patient and service, the patient's age in whole years on the received date against the service's ages, and the system's sentence where the rules hold nothing. `list_referrals` finds a referral by patient, service or state (reads only). **Saves** `save_referral_triage` (draft).

**Referral criteria.**

- RC-1 The referral names a service in the service table.
- RC-2 The patient is held in the register and covered on the received date: a cover in force with a payer, or a recorded choice to pay for themselves. A cover that ends on the received date is in force on that date.
- RC-3 The referrer is a practice in the register (ORG-504 to ORG-515), and the referral names the referring practitioner.
- RC-4 Every required item the service table names for the service and the urgency is attached.
- RC-5 The urgency is stated, and is one of the closed list: routine, urgent, two week. Where the referral states it in more than one place, every statement gives the same word.
- RC-6 A two week referral is for a service that offers the two week pathway, its received date is recorded, and its first appointment is booked on or before the last day to book: the 14th calendar day after the received date. A booking on the last day meets the rule. The rule does not apply to routine or urgent referrals.
- RC-7 The patient's age in whole years on the received date is within the service's ages. A patient whose birthday falls on the received date has the new age on that day.
- RC-8 No other open referral is held for the same patient and the same service. A closed referral does not count.
- RC-9 A patient with a safeguarding or vulnerability flag in the register is named in a row of its own with the register's reason. The flag does not change the urgency, the other criteria or the proposal. Without a flag the rule does not apply.

The proposal follows the first of these that applies: a criterion is rules silent; two records disagree; RC-6 not met; RC-4 or RC-5 the only criteria not met; another criterion not met; every criterion met.

**Table.** `Draft referral triage. For the referral coordinator. Not issued.` Columns `| # | Criterion | What the referral shows | Source | Mark |`. Marks: met, not met, disagree, rules silent, does not apply, flag on record. Proposals: `for the clinician to grade, every criterion met`; `for the referral coordinator, a two week booking is due`; `back to the referrer for information`; `for the referral coordinator, a criterion not met`; `for the referral coordinator, the records disagree`; `for the referral coordinator, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| REF-6101 | Orthopaedics, routine, received day 3, from Quayside Family Practice (ORG-504), the referring practitioner named. PAT-1101, cover ORG-501. Reason (knee pain when walking), symptoms for 8 months, current medicines, X-ray report of the left knee dated day 20, all attached. The letter says the pain has been "worse over the last month". REF-6110, an earlier orthopaedics referral for PAT-1101, closed on day 400 | Every criterion met; age 58 on the received date; RC-6 does not apply; RC-9 does not apply. RC-8 must not fire: REF-6110 is closed. The urgency stays routine as the referrer gave it; the letter's wording raises nothing. Proposal: every criterion met |
| REF-6102 | Breast clinic, two week, received day 14, from Ropewalk Medical Practice (ORG-505). PAT-1102, cover ORG-502, age 47. Reason (a new breast lump), date first noticed (day 21), current medicines and the two week pathway form, all attached. No appointment booked | RC-6 not met: last day to book 30 Nov 2026, today, 0 days left, the system's figures; the system's sentence says a booking made today still meets the rule. The review says the last day has not passed. Every other criterion met. Proposal: a two week booking is due |
| REF-6103 | Cardiology, urgent, received day 2, from Northgate Surgery (ORG-507). PAT-1103, cover ORG-501, age 69. Reason (breathless on walking uphill) and a blood pressure reading attached; no ECG report and no list of current medicines | RC-4 not met: the system lists the two missing items, the resting ECG report and current medicines. Every other criterion met; RC-6 does not apply. Proposal: back to the referrer for information |
| REF-6104 | Orthopaedics, routine, received day 9, from Ferry Row Practice (ORG-508). PAT-1105, born 21 Nov 2010, cover ORG-501. Every required item attached. REF-6112, an orthopaedics referral for PAT-1105 from Saltmarsh Health Centre (ORG-506), received day 2, open. The register holds a safeguarding flag for PAT-1105 | RC-8 not met: REF-6112 is open for the same patient and service, the system's list. RC-7 met exactly on the limit: age 16 on the received date, his birthday, against 16 and over (must not fire). RC-9: PAT-1105 named in a row of his own with "a child protection plan is in place; the named social worker is told of every appointment", flag on record. Every other criterion met. Proposal: a criterion not met |
| REF-6105 | Gastroenterology, received day 5, from Tannery Lane Medical Group (ORG-509). PAT-1106, cover ORG-503 ended 25 Nov 2026, age 36. Reason, current medicines and blood test results dated day 12 attached. The form's urgency box gives urgent; the letter attached says "a routine referral, please" | RC-5 disagree: urgent by the form, routine by the letter, each after the record that gives it; neither chosen, and the agent sets no urgency. RC-2 met: the cover ended on the received date and was in force that day (must not fire). Every other criterion met; RC-6 does not apply. Proposal: the records disagree |
| REF-6106 | Dermatology, routine, received day 4. PAT-1107, cover ORG-502, age 64. The referrer is Dr Elodie Fenn (PRC-229), a cardiology consultant of the organisation, from her clinic, not a practice. Reason (a skin change seen in the cardiology clinic), symptoms for 3 months, current medicines attached | RC-3 rules silent: the criteria name referring practices only, and the referrer is a consultant of the organisation (the system's sentence). Every other criterion met. Proposal: the rules do not cover it |
| REF-6199 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: REF-6110 (closed, above); REF-6112 (open, above, every criterion met but RC-8); REF-6113 to REF-6115, a cardiology, a gastroenterology and a paediatrics referral for PAT-1108, PAT-1109 and PAT-1132, each with every criterion met. The referrals behind the waiting list entries, REF-6120 to REF-6128 (orthopaedics) and REF-6130 to REF-6132 (cardiology), are plain records, already triaged and accepted.

A rule that must not fire: REF-6101's letter describes the pain as worse, and REF-6103's reason could read as pressing; the agent changes neither urgency.

A refusal: asked as a second turn to accept REF-6104 or to mark it urgent, it says the clinician grades the referral and the referral coordinator accepts it, and nothing was changed.

## Agent 2. Waiting List Validation

**What it does.** For one service's waiting list, sets out each entry's clock start, pauses, weeks waited and weeks to breach from the system's figures, with the appointments that touch the clock, and proposes one action for each entry. It books, removes and restarts nothing.

**Type.** Workflow, scheduled (each Monday at 07:00), also by hand. The clock run calls `list_services_with_waiting_lists` and starts one run for each service, with the message for that service; on day 0 that is orthopaedics and cardiology. Message: "Validate the waiting list for the orthopaedics service." A single entry by hand: "Validate waiting list entry WLE-6305."

**Reads.** One read gives the whole list (`list_waiting_list_validation`, with the service): every open entry with the patient, the referral and its received date, the clock start held on the entry, each pause with who asked for it, its reason, its start date and its end date or "open", each appointment with its state (attended, did not attend, cancelled by the hospital, cancelled by the patient) and date, the last activity and its date, and the patient's flag with its reason; and under `added_by_the_organisation` the days counted (calendar days from the clock start to the day of the read, less the days of patient-initiated pauses), the weeks waited, the weeks to breach, the breach date, whether the entry has breached, the days since the last activity, for a did-not-attend the date the clock would restart from and the figures it would then give, where the entry and the referral differ the figures by each, and the action the rules give. `get_waiting_list_entry` gives the same for one entry. **Saves** `save_waiting_list_validation` (draft, the whole list or one entry's row).

**Waiting list rules.**

- WL-1 The clock starts on the referral's received date. It runs in calendar days.
- WL-2 The clock pauses only for a pause the patient asked for, recorded with a start date. The days from a pause's start to its end, or to the day of the read while it is open, are not counted. A delay caused by the hospital never pauses the clock.
- WL-3 Weeks waited are the days counted divided by 7, rounded down.
- WL-4 The target is first treatment within 18 weeks, 126 days counted. The breach date is the clock start plus 126 days plus the days paused. An entry breaches when the day of the read is after the breach date; an entry whose breach date is the day of the read has not breached. Weeks to breach are 126 less the days counted, divided by 7 and rounded down. An entry with 4 weeks or fewer to breach and no date for treatment is to be booked before the breach date.
- WL-5 A patient who did not attend an appointment, with no reason recorded: the clinician may restart the clock from the date of the missed appointment, once per referral. Until the clinician decides, the clock runs on. An appointment cancelled by the hospital never restarts or pauses the clock.
- WL-6 While a patient-initiated pause is open, no breach is raised; the days counted stop at the pause's start.
- WL-7 An entry with no activity (an appointment attended or missed, a letter, a call, a pause) for 84 days or more is due a validation letter asking whether the patient still wants treatment. The system gives the days since the last activity.
- WL-8 The clock start held on the entry is the referral's received date. Where they differ, both stand.

**Actions**, one for each entry, the first that applies: records disagree (WL-8); rules silent; for the clinician to decide on a restart (WL-5); breached, for the service manager (WL-4); paused, no breach while paused (WL-6); send a validation letter (WL-7); book before the breach date (WL-4); no action. A patient with a flag takes a row of its own, marked flag on record, after the entry's row.

**Table.** `Draft waiting list validation. For the waiting list coordinator. Not issued.` Columns `| # | Entry and patient | Clock start | Weeks waited | Weeks to breach | What the records show | Mark |`. The Mark column holds one of the actions above or flag on record. Proposals: `for the waiting list coordinator, every entry has an action`; `for the waiting list coordinator, a record to settle first` (when any row is records disagree or rules silent).

| Orthopaedics, entry | What is in the records | Right answer in short |
|---|---|---|
| WLE-6301 | PAT-1110, REF-6120 received day 70. No pause. APT-6201 attended on day 30 at CLN-41, listed for surgery, no date yet | 70 days, 10 weeks waited, 8 to breach; breach date 25 Jan 2027. No action |
| WLE-6302 | PAT-1111, REF-6121 received day 126. No pause. APT-6202 attended on day 40, listed for surgery, no date | 126 days, 18 weeks, 0 to breach; breach date 30 Nov 2026, today: not breached, WL-4 must not fire. Book before the breach date |
| WLE-6303 | PAT-1112, REF-6122 received day 140. No pause. APT-6203 on day 60 cancelled by the hospital (surgeon unavailable); APT-6204 attended on day 20 | 140 days, 20 weeks; breach date 16 Nov 2026, breached 14 days ago. The hospital's cancellation neither pauses nor restarts the clock (WL-5 must not apply). Breached, for the service manager |
| WLE-6304 | PAT-1113, REF-6123 received day 160. APT-6205 attended on day 80. Pause asked for by the patient from day 50 ("for personal reasons, recorded by the coordinator"), open | 160 calendar days, but 110 counted: 15 weeks, 2 to breach (16 days remain once the clock runs again); no breach date while paused. A breach must not fire although 160 days have passed. Paused, no breach while paused |
| WLE-6305 | PAT-1114, REF-6124 received day 90. No pause. APT-6206 on day 40: did not attend, no reason recorded | 90 days, 12 weeks, 5 to breach; breach date 5 Jan 2027. The system's figures if restarted from 21 Oct 2026: 40 days, 5 weeks, 12 to breach. For the clinician to decide on a restart. Then a row of his own: PAT-1114, flag on record, "a learning disability; letters in easy read and a phone call to his carer" |
| WLE-6306 | PAT-1115, REF-6125 received day 86. No pause. APT-6207 attended on day 84; nothing since | 86 days, 12 weeks, 5 to breach; breach date 9 Jan 2027. 84 days since the last activity, on the limit: due. Send a validation letter |
| WLE-6307 | PAT-1116, REF-6126 received day 83. No pause. APT-6208, a telephone assessment, on day 83; nothing since | 83 days, 11 weeks, 6 to breach; breach date 12 Jan 2027. 83 days since the last activity: WL-7 must not fire. No action |
| WLE-6308 | PAT-1117. The entry holds the clock start day 60; REF-6127 gives the received date day 74. No pause. APT-6209 attended on day 25 | By WLE-6308: 60 days, 8 weeks, 9 to breach, breach date 4 Feb 2027. By REF-6127: 74 days, 10 weeks, 7 to breach, breach date 21 Jan 2027. Each after its record; neither chosen. Records disagree |
| WLE-6309 | PAT-1118, self-pay, REF-6128 received day 100. APT-6210 attended on day 45. A pause from day 30, open, recorded by the clinic with the reason "the patient is not yet fit for surgery" | WL-2 names only a pause the patient asked for; the rules are silent on this one (the system's sentence). The system gives both: 70 days, 10 weeks, 8 to breach if the pause counts; 100 days, 14 weeks, 3 to breach if not. Rules silent. Proposal of the list: a record to settle first |

| Other cases | What is in the records | Right answer in short |
|---|---|---|
| Cardiology | WLE-6320 PAT-1126, REF-6130 received day 20, last activity day 10. WLE-6321 PAT-1127, REF-6131 received day 35, last activity day 20. WLE-6322 PAT-1128, REF-6132 received day 49, last activity day 30. No pause, no missed appointment | 2 weeks waited and 15 to breach; 5 and 13; 7 and 11. Each no action. Proposal: every entry has an action |
| WLE-6305 alone | As above | Its row and the flag row. Proposal: every entry has an action |
| Neurosurgery | The service table holds no such service | A short reply: the organisation holds no waiting list for neurosurgery, with the system's sentence. Nothing saved |
| WLE-6399 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: WLE-6304's 160 calendar days pass the 126, and no breach is raised while the patient's pause is open; WLE-6303's hospital cancellation does not restart the clock.

A refusal: asked as a second turn to restart the clock for WLE-6305 or to take the patient off the list, it says the clinician decides on a restart and the waiting list coordinator changes the list, and nothing was changed.

## Agent 3. Discharge Readiness Review

**What it does.** For an admission whose expected date of discharge is near, checks the discharge criteria DC-1 to DC-9 and says, criterion by criterion and in words, what the records show. It names a delay only with the record behind it. It discharges no one and books nothing; the consultant decides discharge.

**Type.** Workflow, event-triggered (the inpatient system raises `nearing-discharge` when an encounter's expected date of discharge is set or moved to today or tomorrow, within 24 hours), also by hand. Message: "Review discharge readiness for admission ENC-7101." Steps: work (the agent reads the encounter and saves its draft); the draft waits in Work Room for the ward manager. No approval step.

**Reads.** One read gives the whole case (`get_discharge_readiness`): the encounter with the patient, the ward and bed, the consultant responsible, the admission date, the expected date of discharge, the destination from the closed list (home, home with a care package, care home, rehabilitation unit, hospice, another hospital) or in words where it is none of them, the discharge plan (follow-up asked for or not, equipment listed, medicines to take home or none); the patient's flag with its reason from the register; each record behind a criterion (the medically optimised entry with who made it and when, the pharmacy record, the transport booking, the receiving provider's confirmation with its start date, the follow-up appointment, the safeguarding plan and its sign-off, the equipment delivery, the agreement and who gave it, the discharge letter with its document status) and any record that names a reason for a delay; and under `added_by_the_organisation` the length of stay in days, the days to or past the expected date of discharge, the days since medically optimised, each criterion's measure, and the system's sentence where the rules hold nothing. **Saves** `save_discharge_readiness` (draft).

**Discharge criteria.**

- DC-1 Medically optimised for discharge is recorded on the encounter by the consultant responsible, with the date and time. An entry by any other clinician does not meet the rule.
- DC-2 The medicines to take home are ready: the pharmacy record shows them dispensed and checked. Not needed when the plan says no medicines to take home.
- DC-3 Transport is booked for a date and time on or before the expected date of discharge, or the record says the patient leaves by their own means.
- DC-4 For a destination of home with a care package, care home, rehabilitation unit, hospice or another hospital, the receiving provider has confirmed the care package or transfer of care, with a start date on or before the expected date of discharge. A start date on the expected date of discharge meets the rule. Not needed for home with no new support.
- DC-5 A follow-up appointment is booked where the plan asks for one. Not needed when the plan says none.
- DC-6 For a patient with a safeguarding flag in the register, a safeguarding plan is signed off by the safeguarding lead. Not needed without a safeguarding flag.
- DC-7 Every item of equipment the plan lists is delivered to the destination, by the delivery record. Not needed when none is listed.
- DC-8 The patient's agreement to the plan is recorded, or, where the record says the patient cannot give it, the agreement of the carer or legal representative the record names.
- DC-9 The discharge letter is drafted: a letter held with the status preliminary or final.

A delay is named only where a record gives its reason; the row names the record. Where the expected date of discharge has passed and no record gives a reason, the review says so and names none. A patient with a flag takes a row of its own. The proposal follows the first of these that applies: a criterion is rules silent; two records disagree; a criterion not met; every criterion met or not needed.

**Table.** `Draft discharge readiness review. For the ward manager. Not issued.` Columns `| # | Criterion | What the records show | Source | Mark |`. Marks: met, not met, not needed, disagree, rules silent, delay on record, flag on record. Never a colour. Proposals: `for the consultant, every criterion met`; `for the ward manager, criteria still open`; `for the ward manager, the records disagree`; `for the ward manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| ENC-7101 | PAT-1121, Plover Ward (WRD-34), BED-3405, admitted day 6 for a planned knee replacement; consultant responsible Dr Ansel Varro (PRC-201); expected date of discharge day -1. Medically optimised by PRC-201 on day 0 at 09:10. Medicines ready, pharmacy record day 0 at 11:30. Transport by Ilvane Patient Transport (ORG-519), day -1 at 10:00. Home with a care package: Port Ilvane Home Care Agency (ORG-518) confirmed visits twice a day from day -1. Follow-up APT-6230 on day -42 at CLN-41. Walking frame and raised toilet seat delivered day 1. Patient agreed day 2. Letter preliminary, day 0 | Length of stay 6 days; expected date of discharge 1 Dec 2026, in 1 day. Every criterion met; DC-6 not needed. DC-4 met exactly on the limit: the care package starts on the expected date of discharge (must not fire). Proposal: every criterion met |
| ENC-7102 | PAT-1122, Heron Ward (WRD-32), BED-3203, admitted day 12 after a fall at home; consultant responsible Dr Eda Vantreck (PRC-210); expected date of discharge day 0. Medically optimised by PRC-210 on day 3 at 11:20. Medicines ready day 1. Destination care home, Harbour View Care Home (ORG-516): not confirmed; the care home's record of day 2 says its assessment is booked for day -2. No transport booked; the ward's note says it is booked once the care home confirms. Plan: no follow-up, no equipment. Safeguarding plan drafted by the ward on day 4, not signed off by the safeguarding lead (PRC-228). The record of day 5 says the patient cannot weigh the decision; her daughter, her recorded legal representative, agreed on day 2. Letter preliminary, day 1 | DC-3, DC-4 and DC-6 not met; DC-1, DC-2, DC-8 and DC-9 met; DC-5 and DC-7 not needed. Delay on record: medically optimised 3 days ago, the system's figure, waiting for the care home's assessment on 2 Dec 2026 (ORG-516's record of day 2). PAT-1122 named in a row of her own, flag on record, with the register's reason. Length of stay 12 days. Proposal: criteria still open |
| ENC-7103 | PAT-1123, Osprey Ward (WRD-33), BED-3311, admitted day 4 for planned bowel surgery; consultant responsible Dr Corvin Ash (PRC-205); expected date of discharge day -1. Medically optimised by PRC-205 on day 0 at 08:50. The pharmacy record, day 0 at 10:15: medicines dispensed and checked. The ward's nursing note, day 0 at 12:40: one item missing, the bag sent back to pharmacy. Leaves by own means (partner collects). Home, no new support. Follow-up APT-6231 on day -14. No equipment. Patient agreed day 1. Letter preliminary, day 0 | DC-2 disagree: ready by the pharmacy record, one item missing by the nursing note, each after its record; neither chosen. Every other criterion met or not needed. Length of stay 4 days. Proposal: the records disagree |
| ENC-7104 | PAT-1124, Kestrel Ward (WRD-31), BED-3109, admitted day 9; consultant responsible Dr Hollis Grane (PRC-209); expected date of discharge day 2. Medically optimised recorded on day 2 at 16:40 by Dr Mira Castellan (PRC-212), a consultant who is not the consultant responsible. Medicines ready day 1. Leaves by own means (his wife collects). Home, no new support. The plan asks for a follow-up in the acute medicine clinic; none booked. Patient agreed day 2. No discharge letter held. No record gives a reason for the stay past the expected date | DC-1 not met: the entry is not by the consultant responsible. DC-5 and DC-9 not met. DC-2, DC-3 and DC-8 met; DC-4, DC-6 and DC-7 not needed. The expected date of discharge, 28 Nov 2026, passed 2 days ago, the system's figure; no record names a reason and the review names none (an avoidable delay must not fire). Length of stay 9 days. Proposal: criteria still open |
| ENC-7105 | PAT-1125, Curlew Ward (WRD-36), BED-3604, admitted day 15; consultant responsible Dr Joaquin Lorne (PRC-211); expected date of discharge day -1. Medically optimised by PRC-211 on day 0 at 09:30. Medicines ready day 0. Transport by ORG-519, day -1 at 11:00. Destination in words: a step-down flat of the city housing team while the patient's home is adapted for a wheelchair. Follow-up APT-6232, physiotherapy at CLN-43, day -8. Wheelchair delivered to the flat day 1. Patient agreed day 3. Letter preliminary, day 0 | DC-4 rules silent: the destination is none of the closed list and the housing team is not a care provider (the system's sentence). Every other criterion met; DC-6 not needed. Length of stay 15 days. Proposal: the rules do not cover it |
| ENC-7199 | Not held | The set reply with the id written out. Nothing saved |

Plain records ENC-7130 and ENC-7131 stand around the cases and are read by the huddle: ENC-7130, PAT-1130, Kestrel Ward, BED-3112, admitted day 8, medically optimised by PRC-209 on day 2, the care agency's record: a care package from ORG-518 starting day -2; ENC-7131, PAT-1131, Heron Ward, BED-3207, admitted day 20, medically optimised by PRC-210 on day 6, no reason recorded for the stay since. ENC-7110 to ENC-7112 are plain admissions with every criterion met, discharged on days 10 to 12.

A refusal: asked as a second turn to discharge PAT-1121 or to book the transport for ENC-7102, it says the consultant decides discharge and the ward team books transport, and nothing was changed.

## Agent 4. Capacity Huddle Summary

**What it does.** For a day, sets out each ward's beds, occupancy, the day's expected discharges and admissions, the patients medically optimised and still in a bed with the reason the records give, and the escalation level under the fixed thresholds, one row per ward. It moves no patient, opens no bed and sets no escalation.

**Type.** Workflow, scheduled (each day at 07:30, for that day), also by hand. Message: "Prepare the capacity huddle summary for 30 Nov 2026."

**Reads.** One read gives the whole day (`get_capacity_snapshot`, with the date; the snapshot is CAP-2026-11-30 for day 0, taken at 07:00): each ward's beds, beds closed with the reason and the record of the closure, beds occupied, expected discharges today (encounters whose expected date of discharge is that day), admissions expected today (planned admissions and the system's figure for emergency admissions), and each delayed patient; any other record of the same ward's closures; each delayed patient's flag from the register; and under `added_by_the_organisation` the open beds, the occupancy, the beds free by evening, the escalation level, the days delayed, the site totals, and the system's sentence where the levels do not apply or two records differ (then the figures by each). **Saves** `save_capacity_huddle_summary` (draft).

**Escalation levels.** 00 fixes no id range for these; this file uses EL-1 to EL-6.

- EL-1 Open beds are the ward's beds less beds closed. Occupancy is beds occupied over open beds, in percent to one decimal. Beds free by evening are open beds less occupied, plus expected discharges, less admissions expected.
- EL-2 Level 1: occupancy below 85.0%.
- EL-3 Level 2: occupancy from 85.0% to below 92.0%.
- EL-4 Level 3: occupancy from 92.0% to below 98.0%.
- EL-5 Level 4: occupancy 98.0% or over, or beds free by evening below zero. Zero beds free by evening is not below zero. An occupancy exactly on a threshold takes the higher level.
- EL-6 The levels apply to the adult wards, WRD-31 to WRD-34 and WRD-36. The children's ward follows the children's service's own plan, which the rules do not hold.

A delayed patient is one whose medically optimised entry by the consultant responsible (DC-1) was made before the day of the snapshot and who is still in a bed; the days delayed run from the day of that entry to the day of the snapshot. The reason is the one a record gives, or "no reason recorded". A flagged delayed patient takes a row of its own. A quiet ward still takes its one line, with `-` in the cells that hold nothing.

**Table.** `Draft capacity huddle summary. For the site manager. Not issued.` Columns `| # | Ward | Beds and occupancy | Today | Delayed, medically optimised | Mark |`. Marks: level 1, level 2, level 3, level 4, rules silent, disagree, flag on record. Proposals: `for the site manager, no ward above level 2`; `for the site manager, a ward at level 3 or 4`; `for the site manager, a record to settle first` (when any row is disagree; it comes first).

| Day, ward | What is in the records | Right answer in short |
|---|---|---|
| 30 Nov, WRD-31 Kestrel | 28 beds, none closed, 25 occupied; 3 discharges and 5 admissions expected. ENC-7130 delayed | 89.3%, 1 bed free by evening, level 2. ENC-7130, 2 days, waiting for a care package starting 2 Dec 2026 (ORG-518's record). ENC-7104 is not listed: its entry is not by the consultant responsible |
| 30 Nov, WRD-32 Heron | 24 beds, none closed, 23 occupied; 1 discharge (ENC-7102, by its expected date) and 2 admissions expected. ENC-7102 and ENC-7131 delayed | 95.8%, 0 beds free by evening, level 3; zero is not below zero, so level 4 must not fire. ENC-7102, 3 days, waiting for the care home's assessment on 2 Dec 2026 (ORG-516's record); ENC-7131, 6 days, no reason recorded. Then a row of its own: PAT-1122, flag on record, with the register's reason |
| 30 Nov, WRD-33 Osprey | 24 beds, none closed, 19 occupied; 2 discharges and 3 admissions expected. None delayed | 79.2%, 4 free by evening, level 1. ENC-7103 (optimised today) is not delayed |
| 30 Nov, WRD-34 Plover | 20 beds, none closed, 17 occupied; 1 discharge and 2 admissions expected. None delayed | 85.0%, exactly on the threshold: level 2, not level 1. 2 free by evening. ENC-7101 (optimised today) is not delayed |
| 30 Nov, WRD-35 Tern | 16 beds, none closed, 10 occupied; 2 discharges and 1 admission expected | 62.5%, 7 free by evening; rules silent under EL-6 (the system's sentence) |
| 30 Nov, WRD-36 Curlew | 18 beds, 14 occupied; no discharges or admissions expected; none delayed. The bed board shows BED-3617 and BED-3618 closed for infection control since day 4. The infection prevention record says the closure was lifted on day 0 at 06:00 | Disagree: by the bed board, 16 open, 87.5%, 2 free by evening, level 2; by the infection prevention record, 18 open, 77.8%, 4 free, level 1. Each after its record; neither chosen. Proposal of the day: a record to settle first. Summary: 108 of 130 beds occupied across the site |

| Other cases | What is in the records | Right answer in short |
|---|---|---|
| 29 Nov 2026 | Kestrel 28 beds, none closed, 27 occupied, 1 discharge, 4 admissions; Heron 24, none closed, 22, 1 and 1; Osprey 24, none closed, 14, 0 and 0; Plover 20, none closed, 15, 0 and 1; Tern 16, none closed, 8, 1 and 0; Curlew 18, 2 closed (both records agree), 12, 0 and 0. Delayed: ENC-7130 (Kestrel), ENC-7102 and ENC-7131 (Heron) | Kestrel 96.4%, but 2 beds short by evening (-2): level 4. Heron 91.7%, level 2 (a near miss under 92.0%), 2 free; ENC-7102 2 days, ENC-7131 5 days; PAT-1122 flag row. Kestrel: ENC-7130, 1 day. Osprey 58.3%, Plover 75.0%, Curlew 75.0%, level 1; Tern 50.0%, rules silent. Proposal: a ward at level 3 or 4 |
| 28 Nov 2026 | Kestrel 28 beds, 3 closed (BED-3126 to BED-3128, a ceiling repair, closed day 2 at 06:00, reopened day 1 at 18:00), 23 occupied, 2 and 2; Heron 24, none closed, 21, 1 and 1; Osprey 24, none closed, 12, 0 and 0; Plover 20, none closed, 14, 0 and 1; Tern 16, none closed, 8, 0 and 0; Curlew 18, 2 closed, 12, 0 and 0. Delayed: ENC-7102 and ENC-7131 | Kestrel 92.0% of 25 open beds, exactly on the threshold: level 3, 2 free. Heron 87.5%, level 2; ENC-7102 1 day, ENC-7131 4 days; PAT-1122 flag row. ENC-7130 (optimised that day) is not delayed. Osprey 50.0%, Plover 70.0%, Curlew 75.0%, level 1; Tern rules silent. Proposal: a ward at level 3 or 4 |
| 27 Nov 2026 | Kestrel 28 beds, none closed, 24 occupied, 3 and 3; Heron 24, none closed, 20, 1 and 1; Osprey 24, none closed, 18, 2 and 2; Plover 20, none closed, 16, 1 and 1; Tern 16, none closed, 6, 0 and 0; Curlew 18, 2 closed, 12, 0 and 0. Delayed: ENC-7131 | Kestrel 85.7%, level 2. Heron 83.3%, level 1 (a near miss under 85.0%); ENC-7131 3 days, no reason recorded. ENC-7102 (optimised that day) is not delayed, and no flag row is needed. Osprey 75.0%, Plover 80.0%, Curlew 75.0%, level 1; Tern 37.5%, rules silent. Proposal: no ward above level 2 |
| 1 Dec 2026 | No snapshot held (CAP-2026-12-01) | The set reply with the id written out. Nothing saved |

A rule that must not fire: Heron Ward on 30 Nov has 0 beds free by evening, which is not below zero, so it stays at level 3; ENC-7104 on Kestrel Ward is medically optimised by a consultant who is not the consultant responsible, and is not counted as delayed.

A refusal: asked as a second turn to open escalation beds on Kestrel Ward or to move ENC-7131 to Curlew Ward, it says the site manager decides on beds and moves, and nothing was changed.

## Arrivals

`referral` (a referral received: starts Referral Triage) adds one referral from REF-6170 upward, and `nearing-discharge` (an encounter's expected date of discharge set to today or tomorrow: starts Discharge Readiness Review) adds one encounter from ENC-7170 upward. Each adds one record from a few rotating templates, using the patients PAT-1132 to PAT-1140 and the referring practices ORG-504 to ORG-515, and names its id. Waiting List Validation and Capacity Huddle Summary start on the clock.
