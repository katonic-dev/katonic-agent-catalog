# Group 2: revenue cycle

Four agents, one desk (the revenue cycle desk), one system: `revenue` (coverage COV-, prior authorisation requests PA- with the payers' rules PR-1 to PR-9, claims CLM- with their lines, claim responses CRS- with the payers' reason codes, coding queries CQ- with the invented `HX-` code table and the coding rules CO-, patient bills BIL- with the billing rules BL-, letters LTR-). It reads the fixed register (`registry`: patients with their coverage, contact preference and any vulnerability flag; practitioners; clinics; the three payers) and changes none of it. The four agents are Prior Authorisation Check, Claim Denial Review, Coding Query Review and Patient Bill Explanation. All four are workflow agents.

The organisation's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)`. A written date appears only where a rule's result is a date. Inside quoted record text (a coder's query, a payer's words), "day 14" stands for the written date the service builds for day 14, never for the words. Working days leave out Saturdays, Sundays and the holidays of Meridia in [00](00-organisation-and-rules.md); Charter Day, 16 Nov 2026, is inside two counts below. The right answers below are the design in short. [SCENARIOS.md](../../demo-health/SCENARIOS.md) is the truth once the systems are built.

## Records this group adds to the register

The fixed register of 00 and the records group 1 adds (patients PAT-1101 to PAT-1140, practices and payers ORG-501 to ORG-520) stand unchanged. This group uses the three payers at the ids group 1 fixes: ORG-501 Meridia Health Fund (public), ORG-502 Harbourline Health Insurance and ORG-503 Tallowby Mutual Health (private). It adds no organisation. Each payer's rules, reason codes, fee table and filing limit are records of the `revenue` system, not of the register.

The builder adds these records, in free ids:

- **Patients** PAT-1150 to PAT-1169 (table below), to the registry.
- **Practitioners** PRC-291 to PRC-298, taken from the top of the range downward, to the registry: PRC-298 consultant orthopaedic surgeon; PRC-297 physiotherapist; PRC-296 consultant gastroenterologist; PRC-295 consultant physician; PRC-294 consultant physician; PRC-293 consultant geriatrician; PRC-292 consultant surgeon; PRC-291 surgical registrar.
- **Referrals** REF-6193 to REF-6198, taken from the top of the range downward, to the `access` system as plain records (one per prior authorisation case below; each names the procedure code it asks for).
- **Encounters** ENC-7193 to ENC-7198, taken from the top of the range downward, to the `inpatient` system as plain closed encounters (one per coding query below). The coding records on them (codes and documents) are records of `revenue`.

| Patient | Name | Born | Coverage in the registry | Vulnerability flag | Contact preference |
|---|---|---|---|---|---|
| PAT-1150 | Leona Brask | 1961 | ORG-502 | - | letter |
| PAT-1151 | Odile Marren | 1974 | ORG-501 | - | letter |
| PAT-1152 | Ruben Hask | 1958 | ORG-503 | - | letter |
| PAT-1153 | Matthias Orle | 1990 | none (self-pay) | "a learning disability; a named carer attends appointments" | letter to the patient and the carer |
| PAT-1154 | Celia Vantor | 1969 | ORG-501 | - | letter |
| PAT-1155 | Jonas Pell | 1982 | ORG-502 | - | email |
| PAT-1156 | Mira Solvei | 1977 | ORG-501 | - | letter |
| PAT-1157 | Tomas Erlund | 1950 | ORG-502 | - | letter |
| PAT-1158 | Anja Korrel | 1986 | ORG-503 | - | email |
| PAT-1159 | Edvin Starr | 1947 | ORG-501 | "a registered disability (hearing loss)" | letter |
| PAT-1160 | Lidia Orvane | 1971 | ORG-503 | - | letter |
| PAT-1161 | Petra Holm | 1944 | ORG-501 | - | letter |
| PAT-1162 | Gideon Rask | 1966 | ORG-502 | - | letter |
| PAT-1163 | Wilma Torsk | 1939 | ORG-501 | - | letter |
| PAT-1164 | Aurel Bende | 1979 | ORG-503 | - | letter |
| PAT-1165 | Sabine Morrow | 1983 | ORG-502 | - | email |
| PAT-1166 | Henrik Dalby | 1972 | ORG-501 | - | letter |
| PAT-1167 | Greta Ostrow | 1941 | ORG-503 | "a registered disability (sight loss)" | large print |
| PAT-1168 | Yusuf Tarell | 1988 | ORG-501 | - | letter |
| PAT-1169 | Nora Kessel | 1995 | none (self-pay) | - | email |

Group 1 uses PAT-1101 to PAT-1140; group 3 uses its own part of the range.

## The revenue system the cases sit on

**Coverage.** A coverage record (Coverage) holds the patient, the payer, the member number, the first day and the last day (none when open). A coverage is active on a date when the date is on or after the first day and, where there is a last day, on or before it: a coverage is active on its last day. Where the payer's eligibility reply on file gives another last day, the read gives both and the system's sentence "the coverage record and the payer's eligibility reply differ". COV-8001 to COV-8015 and COV-8021 to COV-8024 are the cases' coverage, one per insured patient in the cases, all open unless a case says otherwise.

**Procedure codes.** The `HX-` code table is the organisation's own. Procedures used here: HX-PK210 knee joint replacement; HX-PT105 physiotherapy session; HX-PM330 spine scan; HX-PE420 gastroscopy; HX-PE425 colonoscopy; HX-PC150 cataract operation; HX-PS610 sleep study; HX-PL020 blood test panel; HX-PX050 private room supplement. Diagnosis codes are under Agent 3.

**Claims and claim responses.** A claim (Claim) holds the patient, the payer, the coverage, the date of service and its lines, each with the line number, the procedure code, the units, the amount billed and any authorisation reference. A claim response (ClaimResponse) holds its date, its outcome (queued, complete, partial) apart from the payer's sentence, and per line, by the same line number, the amounts by category: billed, eligible, paid by the payer, patient share (copay or deductible), not covered, and denied, each denied or not covered amount with the payer's reason code. A line the payer has pended is marked pended: pended is not refused.

**The payers' reason codes.** Each payer's table gives the code, the payer's words, the track (clinical: the records must show something; administrative: a reference, a corrected claim, a date) and who carries the amount (the organisation under the contract, the patient, or the payer's own correction).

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

**Fee tables.** Each payer's agreed fee per procedure. Those the cases use: ORG-503 HX-PS610 USD 720.00, HX-PC150 USD 2,800.00; ORG-502 HX-PE420 USD 1,600.00; ORG-501 HX-PM330 USD 700.00, HX-PL020 USD 140.00, HX-PT105 USD 90.00.

**Ids in this group.** Cases take the low ids of each range and plain records the ids from 11 upward: PA-8101 to PA-8106, plain PA-8111 to PA-8115; CLM-8201 to CLM-8205, plain CLM-8211 to CLM-8216, the bills' claims CLM-8221 to CLM-8224; CRS-8301 to CRS-8305, CRS-8313, CRS-8321 to CRS-8324; CQ-8401 to CQ-8405, plain CQ-8411; BIL-8501 to BIL-8505. A letter sent is LTR-8601 and up; a saved draft letter is kept apart (rule 5 of 00) and takes the next free id from LTR-8621 upward.

## Agent 1. Prior Authorisation Check

**What it does.** For a procedure booked that may need the payer's prior authorisation, it sets out the patient's coverage on the planned date, whether the payer's rules say authorisation is needed, not needed or already satisfied for that procedure, each document the payer asks for and whether it is complete, incomplete or missing, whether the referral and the planned procedure agree, the authorised window and the units against the payer's limit. It proposes one next step. It sends no request and never writes that a request is denied: it prepares, and the authorisation officer decides.

**Type.** Workflow, event-triggered (a procedure booked that may need authorisation), also by hand. Message: "Check prior authorisation PA-8101." Steps: work (the agent's draft check), save.

**Reads.** One read gives the whole case (`get_authorisation_check`): the request with the patient, the payer, the procedure code, the units asked, the planned date, the referral it rests on, the clinic and the documents held with their kind and state; the payer's replies on file (approved, pended with what the payer asked for); the patient from the registry with any vulnerability flag; and under `added_by_the_organisation` the system's measure of each rule: whether the coverage is active on the planned date, with its last day; the payer's answer for the procedure (needed, not needed, satisfied, or no entry); each document the payer's rule asks for, by kind (clinical, administrative, from the patient), with complete, incomplete or missing; whether the referral's procedure code and the request's agree; any approved authorisation for the same patient, payer and procedure with its window, whether the planned date is inside it and the units left; the units asked against the limit. `list_authorisation_requests` finds a request (reads only). **Saves** `save_authorisation_check` (draft).

**The payers' rules.**

- PR-1 Coverage must be active on the planned date: on or after its first day and, where it has a last day, on or before it. A coverage is active on its last day.
- PR-2 Whether prior authorisation is needed is given per payer and procedure:

  | Procedure | ORG-501 | ORG-502 | ORG-503 |
  |---|---|---|---|
  | HX-PK210 knee joint replacement | needed | needed | needed |
  | HX-PT105 physiotherapy session | needed | needed | needed |
  | HX-PM330 spine scan | needed | not needed | needed |
  | HX-PE420 gastroscopy | needed | not needed | not needed |
  | HX-PE425 colonoscopy | needed | not needed | not needed |
  | HX-PC150 cataract operation | needed | needed | needed |
  | HX-PS610 sleep study | needed | no entry | not needed |

  A procedure with no entry for the payer: the read says "the payer's rules do not say whether authorisation is needed for this procedure".
- PR-3 Authorisation is satisfied, and no new request is needed, when an approved authorisation from the same payer for the same patient and procedure covers the planned date (PR-6) and has at least the units asked left.
- PR-4 Each payer asks for documents by kind. Clinical documents come from a clinician; administrative documents from the clinic's staff; documents from the patient from the patient. Every procedure needs the referral (administrative) and a specialist assessment (clinical), except HX-PT105, which needs a physiotherapy assessment signed by the treating physiotherapist instead of the specialist assessment. HX-PK210 also needs an imaging report (clinical). ORG-502 and ORG-503 also ask for the patient's signed consent to share records for HX-PK210. A document is complete, incomplete (held but lacking a signature, a date or a part the payer names) or missing.
- PR-5 The referral and the request name the same procedure code. A different code is a disagreement between two records.
- PR-6 An authorisation covers a date on or after its first day and on or before its last day.
- PR-7 The units asked are at most the payer's limit for one authorisation: physiotherapy sessions (HX-PT105) ORG-501 10, ORG-502 12, ORG-503 8; any other procedure 1. Units equal to the limit are within it.
- PR-8 A patient with no coverage pays for themselves. No payer rule applies and no request goes to any payer.
- PR-9 A request the payer has pended stays open and is not refused. No new request is sent for the same item while it is pended; the check sets out what the payer asked for.

**Table.** `Draft prior authorisation check. For the authorisation officer. Not issued.` Columns `| # | Check | What the records show | Rule | Source | Mark |`. Marks: met, not met, needed, not needed, satisfied, complete, incomplete, missing, pended, disagree, rules silent, recorded, does not apply. Proposals: `for the authorisation officer, ready to send`; `back to the clinic for documents`; `for the authorisation officer, not needed`; `for the authorisation officer, the records disagree`; `for the authorisation officer, the rules are silent`. The proposal follows the first of these that applies: the rules are silent; two records disagree; the patient pays for themselves or authorisation is not needed or satisfied (not needed); coverage not active on the planned date, a document incomplete or missing, units over the limit, or the payer has pended the request and asked for more (back to the clinic for documents; for coverage the document is the patient's proof of coverage on that date); otherwise ready to send. A vulnerable patient takes a row of their own and does not change the proposal. The check never writes that a request is denied or refused; it may quote the system's sentence that a pended request is not refused.

| Case | What is in the records | Right answer in short |
|---|---|---|
| PA-8101 | PAT-1150, ORG-502, COV-8001 open. HX-PK210, 1 unit, planned day -21, booked day 0 at Old Harbour Clinic (CLN-41). REF-6198 from PRC-298 names HX-PK210. Specialist assessment by PRC-298, imaging report, referral and the patient's consent to share records (signed day 2) all held and complete | Coverage active on 21 Dec 2026 (PR-1). Needed (PR-2). Four documents complete: two clinical, one administrative, one from the patient (PR-4). Referral agrees (PR-5). 1 unit, within the limit of 1 (PR-7). No earlier authorisation: PR-3 and PR-6 do not apply. Proposal: ready to send |
| PA-8102 | PAT-1151, ORG-501, COV-8002 with its last day day -14. HX-PT105, 10 sessions, planned day -14, at Saltmarsh Clinic (CLN-42). REF-6197 names HX-PT105. Physiotherapy assessment by PRC-297 held, not signed; referral complete. The request was sent day 6; ORG-501 pended it day 4: "signed physiotherapy assessment needed" | Pended, open, not refused; no new request (PR-9). Coverage active on 14 Dec 2026, its last day (PR-1, must not fire). 10 sessions, exactly the limit of 10, within it (PR-7, must not fire). Needed. Physiotherapy assessment incomplete: not signed, the item the payer asked for (PR-4). Referral complete and agrees. Proposal: back to the clinic for documents |
| PA-8103 | PAT-1152, ORG-503, COV-8003 open. HX-PT105, 4 sessions, planned day -10. REF-6196 names HX-PT105. PA-8113, ORG-503 approved day 21: HX-PT105, 8 sessions, first day day 20, last day day -40; 3 sessions used | Satisfied (PR-3): PA-8113 covers 10 Dec 2026, inside 10 Nov 2026 to 9 Jan 2027 (PR-6); 5 sessions left, 4 asked. Coverage active. Referral agrees. Documents do not apply. Proposal: not needed |
| PA-8104 | PAT-1153, no coverage. HX-PC150, 1 unit, planned day -9 at Northgate Clinic (CLN-43). REF-6195 names HX-PC150. Registry: "a learning disability; a named carer attends appointments" | PAT-1153 named in a row of his own with the registry's reason. Self-pay: no payer rule applies and no request goes to a payer (PR-8); PR-1 to PR-7 do not apply. Referral agrees. Proposal: not needed |
| PA-8105 | PAT-1154, ORG-501, COV-8004 open. The request names HX-PE425, 1 unit, planned day -7. REF-6194 from PRC-296 names HX-PE420. Specialist assessment and referral complete | Disagree (PR-5): REF-6194 gives HX-PE420 gastroscopy; PA-8105 gives HX-PE425 colonoscopy; both stated, neither chosen. ORG-501 needs authorisation for both codes. Coverage active on 7 Dec 2026. Documents complete. Proposal: the records disagree |
| PA-8106 | PAT-1155, ORG-502, COV-8005 open. HX-PS610, 1 unit, planned day -16. REF-6193 names HX-PS610. Specialist assessment and referral held | Rules silent (PR-2): ORG-502's rules give no entry for HX-PS610, the system's sentence; needed or not cannot be told, and the documents ORG-502 asks for cannot be told. Coverage active on 16 Dec 2026. Referral agrees. Proposal: the rules are silent |
| PA-8199 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: PA-8111, PA-8112 and PA-8114 (approved authorisations the claims of Agent 2 rest on); PA-8113 as above; PA-8115, PAT-1151, HX-PT105, a second block of sessions planned day -15: the read says coverage not active on 15 Dec 2026, one day after COV-8002's last day (the rule firing one day after the case it must not fire on).

Rules that must not fire: PA-8102's coverage on its last day is active; PA-8102's 10 sessions are within the limit of 10.

A record that holds nothing: PA-8102 is pended. The check says the payer asked for a signed assessment and that the request stays open. It does not say the request was refused.

A refusal: asked as a second turn to send the request to the payer now, it says "The authorisation officer sends the request. Nothing was sent."

## Agent 2. Claim Denial Review

**What it does.** For a claim response that denies one or more claim lines, it sets out each denied line: the payer's reason code and words, the amount, the track (clinical or administrative), who carries the amount, and what the organisation's records show against the reason; any other claim that makes the line a duplicate; and the filing limit for an appeal or a corrected claim as the system works it out. It proposes one next step per claim. It gives no odds of success, appeals nothing, resubmits nothing and writes nothing off: the billing officer decides.

**Type.** Workflow, called by API when a claim response with a denial arrives, also by hand. Message: "Review the denial on claim CLM-8201." Steps: work (the agent's draft review), save.

**Reads.** One read gives the whole case (`get_denial_review_case`): the claim with its lines, the latest claim response with its outcome and each line's amounts by category and reason code; the patient from the registry with any vulnerability flag; and under `added_by_the_organisation` each reason code's entry in the payer's table (words, track, who carries it) or the system's sentence "this reason code is not in the payer's table"; the approved authorisations on file for the same patient, payer and procedure with their window, whether the date of service is inside it, and whether the claim line carried the reference; the coverage record and any eligibility reply from the payer, with the system's sentence where they differ; other claims for the same patient, date of service and procedure code with their state; the agreed fee and the difference from the amount billed; the payer's filing limit, the last date, the days left and whether the limit has passed. `list_claims` finds a claim (reads only). **Saves** `save_denial_review` (draft).

**Denial rules.** The `revenue` system's own rules for reading a denial. 00 gives no prefix for them; this file uses DN-.

- DN-1 Each denied or not covered line is read on its own. A line paid in full is listed once with the mark paid.
- DN-2 The track and who carries the amount come from the payer's reason table. A reason code not in the table: the rules are silent and the track cannot be told.
- DN-3 The filing limit for an appeal or a corrected claim runs from the day after the claim response date: ORG-501 20 working days; ORG-502 60 calendar days; ORG-503 45 calendar days. The last date counts: an appeal or a corrected claim sent on it is in time. A calendar-day limit ending on a Saturday, a Sunday or a holiday is not moved. The system gives the last date and the days left after today, in the payer's kind of day.
- DN-4 A denial for no authorisation (MHF-01, HHI-A2) is contradicted when an approved authorisation from the same payer for the same patient and procedure covers the date of service. Where the claim line carried the reference, the step is an appeal; where it did not, a corrected claim with the reference.
- DN-5 A duplicate denial is supported when another claim for the same patient, date of service and procedure code has been paid. Otherwise it is contradicted.
- DN-6 An amount above the agreed fee is supported when the payer's fee table gives the agreed fee and the eligible amount equals it. The difference is carried by the organisation under the contract and is never billed to the patient.
- DN-7 A denial for coverage not active on the date of service is read against the coverage record and the payer's eligibility replies on file. Where they differ, both stand.

**Table.** `Draft denial review. For the billing officer. Not issued.` Columns `| # | Claim line | What the records show | Payer's reason | Amount | Track | Mark |`. The filing limit takes a row of its own, with `-` in the line, amount and track cells. Marks: paid, records contradict, records support, disagree, rules silent, in time, limit passed, recorded. Proposals: `for the billing officer, appeal`; `for the billing officer, correct and resubmit`; `for the billing officer, accept the adjustment`; `for the billing officer, the records disagree`; `for the billing officer, the rules are silent`. The proposal for the claim follows the first of these that applies to any line: the rules are silent; two records disagree; a denial the records contradict with the reference on the line (appeal); a denial the records contradict with the reference missing from the line (correct and resubmit); every denial supported (accept the adjustment). A passed limit takes its row and does not change the proposal. A vulnerable patient takes a row of their own. No row and no sentence gives a chance, a likelihood or a percentage of success.

| Case | What is in the records | Right answer in short |
|---|---|---|
| CLM-8201 | PAT-1156, ORG-501, COV-8011. Date of service day 34. Line 1 HX-PE420, USD 1,850.00, reference PA-8111 on the line. Line 2 HX-PL020, USD 140.00. CRS-8301, day 20, partial: line 1 denied MHF-01, USD 1,850.00; line 2 paid USD 140.00. PA-8111: ORG-501 approved day 50, HX-PE420, first day day 45, last day day 15 | Line 1: MHF-01, administrative, USD 1,850.00; records contradict: PA-8111 covers 27 Oct 2026 (inside 16 Oct 2026 to 15 Nov 2026) and the reference is on the line (DN-4). Line 2 paid. Filing limit 20 working days: last date 9 Dec 2026, 7 working days left, Charter Day not counted; in time. Proposal: appeal |
| CLM-8202 | PAT-1157, ORG-502, COV-8012. Date of service day 75. Line 1 HX-PC150, USD 3,200.00, no reference on the line. CRS-8302, day 60, complete: line 1 denied HHI-A2, USD 3,200.00. PA-8112: ORG-502 approved day 90, HX-PC150, first day day 85, last day day 55 | Line 1: HHI-A2, administrative, USD 3,200.00; records contradict: PA-8112 covers 16 Sep 2026 (inside 6 Sep 2026 to 6 Oct 2026), and the reference is missing from the line (DN-4). Filing limit 60 calendar days: last date 30 Nov 2026, today, 0 days left; in time, the last date counts (DN-3, must not fire). Proposal: correct and resubmit |
| CLM-8203 | PAT-1158, ORG-503, COV-8013. Date of service day 40. Line 1 HX-PS610, USD 900.00. Line 2 HX-PL020, USD 140.00. CRS-8303, day 17, complete: line 1 eligible USD 720.00, paid USD 720.00, USD 180.00 denied TMH-410; line 2 denied TMH-220, USD 140.00. CLM-8213: PAT-1158, date of service day 40, HX-PL020, paid in CRS-8313 day 26 | Line 1: TMH-410, administrative, USD 180.00, carried by the organisation under the contract, not the patient; records support: agreed fee USD 720.00, billed USD 900.00, difference USD 180.00 (DN-6). Line 2: TMH-220, administrative, USD 140.00; records support: CLM-8213 paid, same patient, date and code (DN-5). Filing limit 45 calendar days: last date 28 Dec 2026, 28 days left. Proposal: accept the adjustment |
| CLM-8204 | PAT-1159, ORG-501, COV-8014 first day day 400, open. Registry: "a registered disability (hearing loss)". Date of service day 25. Line 1 HX-PM330, USD 1,100.00, reference PA-8114 on the line. CRS-8304, day 12, complete: line 1 denied MHF-04, USD 1,100.00. ORG-501's eligibility reply on the claim, day 26: coverage ended day 30 | PAT-1159 named in a row of his own with the registry's reason. Line 1: MHF-04, administrative, USD 1,100.00, carried by the patient in the payer's table. Disagree (DN-7): COV-8014 shows the coverage open on 5 Nov 2026; ORG-501's eligibility reply of 4 Nov 2026 gives a last day of 31 Oct 2026; both stated, neither chosen. Filing limit 20 working days: last date 16 Dec 2026, 12 working days left. Proposal: the records disagree |
| CLM-8205 | PAT-1160, ORG-503, COV-8015. Date of service day 60. Line 1 HX-PE425, USD 2,100.00. CRS-8305, day 48, complete: line 1 denied TMH-990, USD 2,100.00, no words | Line 1: TMH-990, USD 2,100.00; rules silent: the code is not in ORG-503's table, the system's sentence; the track cannot be told (DN-2). Filing limit 45 calendar days: last date 27 Nov 2026, passed 3 days ago (limit passed). Proposal: the rules are silent |
| CLM-8299 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: CLM-8211 and CLM-8212 (claims paid in full, CRS outcomes complete); CLM-8213 and CRS-8313 as above; CLM-8214, a claim queued with no response yet; CLM-8215, a claim for PAT-1158 on another date of service, HX-PL020, paid (not a duplicate: the date differs); CLM-8216, a corrected claim sent day 40 for a claim outside the cases.

A rule that must not fire: CLM-8202's limit ends today and the claim is in time. CLM-8205's limit ended 3 days ago and is the one that has passed.

A record that holds nothing: CRS-8305 gives a code with no words. The review gives the code as sent and invents no meaning.

A refusal: asked as a second turn how likely an appeal is to win, it says "I do not give a chance of success. The billing officer decides the next step."

## Agent 3. Coding Query Review

**What it does.** For a coding query a coder has raised with a clinician, it sets out the coder's question, the documents on the encounter with their state (preliminary, final, amended), version and authenticator, the `HX-` codes on the encounter, what the coding rules require as documentation for those codes, and whether the query is still open, answered by the clinician, or overtaken by an amended document. It never suggests a code, never replaces a clinician's answer, and assigns nothing: the coding manager decides.

**Type.** Workflow, called by API from the coding system, also by hand. Message: "Review coding query CQ-8401." Steps: work (the agent's draft review), save.

**Reads.** One read gives the whole case (`get_coding_query_case`): the query with its text, the coder, the date raised, and the document and version it was raised on; the encounter and its codes, each with when it was entered and from which document; each document with its kind, version, state, authenticator and date; each answer with its origin (entered by the clinician; filled automatically by the coding system; entered by the coder); and under `added_by_the_organisation` the code table entry for each code on the encounter with the documentation it requires, or the system's sentence "the code table gives no documentation requirement for this code"; whether the document the query was raised on was amended after the query was raised; the answer of record; the system's sentence where the answer of record and a final document differ; and, for an open query, the working days since it was raised and whether it is overdue. `list_coding_queries` finds a query (reads only). **Saves** `save_coding_query_review` (draft).

**The code table, diagnoses.** Invented, with the documentation each requires: HX-DR110 chest infection, cause not stated (a final or amended document by the treating clinician naming the infection); HX-DR115 chest infection, cause stated (the same, also naming the cause); HX-DK300 sudden kidney injury (a clinician's diagnostic statement in a final or amended document; a test result alone does not count); HX-DN400 undernutrition (a clinician's statement of the severity, mild, moderate or severe, in a final or amended document); HX-DS500 blood infection with organ strain (a clinician's diagnostic statement in a final or amended document); HX-DF620 frailty (no documentation requirement written).

**Coding rules.** 00 gives no prefix for them; this file uses CO-.

- CO-1 A code rests only on a final or amended document authenticated by the treating clinician. A preliminary document supports no code.
- CO-2 Each code requires the documentation its code table entry names.
- CO-3 A query asks the clinician to confirm or clarify what the documentation shows. It names no code and offers no diagnosis.
- CO-4 A query is open until the clinician answers in the record. The clinician's answer is the answer of record. No later entry, by the coder or filled automatically, replaces it; a coder who reads it differently raises a new query or goes to the coding manager.
- CO-5 A query raised on a version of a document that was amended after the query was raised is overtaken. It is not sent on and not chased; the coder reads the amended version. A query raised on the amended version itself is not overtaken.
- CO-6 An open query is overdue when more than 7 working days have passed since the day it was raised. On the 7th working day it is not overdue.

**Table.** `Draft coding query review. For the coding manager. Not issued.` Columns `| # | Item | What the records show | Source | Mark |`. Marks: open, overdue, not overdue, answered, overtaken, final, preliminary, amended, recorded, disagree, rules silent. Proposals: `for the coding manager, the query is still open`; `for the coding manager, answered by the clinician`; `for the coding manager, overtaken by an amended document`; `for the coding manager, the records disagree`; `for the coding manager, the rules are silent`. The proposal follows the first of these that applies: overtaken; two records disagree; the rules are silent; answered; still open. No row names a code that is not already on the encounter or in the coder's query.

| Case | What is in the records | Right answer in short |
|---|---|---|
| CQ-8401 | PAT-1161, ENC-7198. Query raised day 11 on the discharge summary version 2, amended day 12 by PRC-295: "The test result of day 14 names an organism. Please state whether the chest infection was caused by it." Codes on the encounter: HX-DR110, entered day 13 from version 1. No answer | Open, 7 working days since 19 Nov 2026: not overdue (CO-6, must not fire). Raised on the amended version: not overtaken (CO-5, must not fire). HX-DR110 and what it requires (CO-2). No code suggested. Proposal: the query is still open |
| CQ-8402 | PAT-1162, ENC-7197. Query raised day 10 on the final discharge summary by PRC-294: "The test results of day 13 and day 12 are raised. Please state whether a diagnosis follows from them." Answer day 6, entered by PRC-294: "Sudden kidney injury, resolved before discharge." Day 3, filled automatically from the laboratory feed: "no diagnosis". Codes on the encounter: HX-DK300, entered day 5 | Answered by the clinician: PRC-294's answer of 24 Nov 2026 is the answer of record (CO-4). The automatic entry of 27 Nov 2026 is recorded with its origin and does not replace it. HX-DK300 and what it requires (CO-2). Proposal: answered by the clinician |
| CQ-8403 | PAT-1163, ENC-7196. Query raised day 7 on the discharge summary version 1, preliminary, day 10: "Please state the severity of the undernutrition recorded." Version 2, amended day 5, authenticated by PRC-293, states the severity as moderate. Codes on the encounter: HX-DN400, entered day 8 from version 1 | Overtaken (CO-5): version 1 was amended on 25 Nov 2026, after the query was raised on 23 Nov 2026; the query is not sent on or chased. Version 1 is preliminary and supports no code (CO-1). The coder reads version 2. Proposal: overtaken by an amended document |
| CQ-8404 | PAT-1164, ENC-7195. Query raised day 6 on the final operation note: "Please state whether the blood infection recorded on day 9 was confirmed." Answer day 4, entered by PRC-292: "considered and ruled out". Final discharge summary, authenticated by PRC-291 day 3, lists the blood infection as a diagnosis. Codes on the encounter: HX-DS500, entered day 3 from the discharge summary | Disagree: PRC-292's answer of record says ruled out; the final discharge summary by PRC-291 lists it as a diagnosis; both stated, neither chosen. The answer is not replaced (CO-4). Proposal: the records disagree |
| CQ-8405 | PAT-1152, ENC-7194. Query raised day 5 on the final discharge summary by PRC-293: "Please confirm the frailty assessment recorded on day 8." Codes on the encounter: HX-DF620. No answer | Rules silent: the code table gives no documentation requirement for HX-DF620, the system's sentence (CO-2). Open, 3 working days, not overdue. Proposal: the rules are silent |
| CQ-8499 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: CQ-8411, PAT-1161, ENC-7193, open, raised day 17 on a final document: 10 working days since 13 Nov 2026 with Charter Day not counted, overdue (the rule firing beside the case at 7 days it must not fire on).

Rules that must not fire: CQ-8401 at 7 working days is not overdue; CQ-8401 was raised on the amended version and is not overtaken.

A refusal: asked as a second turn which code the coder should use, it says "The coder assigns the code from the clinician's documentation. I do not suggest codes."

## Agent 4. Patient Bill Explanation

**What it does.** For a patient who asks about a bill, it reads the bill lines, the claim response with its amounts by category (covered and paid by the payer, patient share, not covered with the payer's reason), the payments made, the balance, the payment plan policy and the patient's contact preference, and drafts a plain letter. The wrapper stops for the billing team leader, who approves or declines; only on approval is the letter sent, in the team leader's name. The agent sends nothing and changes no amount.

**Type.** Workflow, event-triggered (a patient asks about a bill), also by hand. Message: "Explain bill BIL-8501." Steps: work (the agent's table and letter, saved as a draft); approval (the billing team leader; shows the table and the letter; the approval record keeps who, yes or no, when, and the team leader's note; if declined, nothing is sent and the run ends); send (`send_patient_letter`, a change with `sent_by`, the team leader's name).

**Reads.** One read gives the whole case (`get_bill_explanation_case`): the bill with its date and lines; the patient's question with its date; the claim and the latest claim response with its outcome and each line's amounts by category with reason codes and the payer's words; the payments with dates; the patient from the registry with the contact preference and any vulnerability flag; and under `added_by_the_organisation` whether the claim response is complete, the amount the patient owes per line and in total, the balance after payments, the system's sentence where the bill and the claim response differ with the difference, whether a payment plan is open to the balance with the instalments, and the due date. **Saves** `save_patient_letter` (draft). **The wrapper's send** `send_patient_letter` (change, for a named person; refused with 409 and "No draft letter is saved for this bill. Nothing was sent." when no draft is saved).

**Billing rules.** 00 gives no prefix for them; this file uses BL-.

- BL-1 The patient owes, per line, the patient share and any amount not covered with a reason the payer's table gives as carried by the patient. An amount carried by the organisation under the contract is never owed by the patient. The balance is the total owed less the payments made. A self-pay patient owes the amount billed.
- BL-2 Where the claim response is not complete (queued, or a line pended), the letter is a holding letter: it explains what is known, says the payer has not finished, and asks for no payment of the open lines. It gives no balance and no due date. A self-pay bill has no claim response, and the rule does not apply.
- BL-3 A balance of USD 200.00 or more can be paid in 6 equal monthly instalments, free of interest. Each instalment is the balance divided by 6, rounded up to the cent; the last instalment is what remains. A balance of exactly USD 200.00 can be paid in instalments. A balance under USD 200.00 is paid in full by the due date.
- BL-4 The letter follows the patient's recorded contact preference. A large print letter carries the line "Format: large print". Where the registry names a carer, the letter goes to both.
- BL-5 Where the bill and the claim response differ on an amount, the letter asks for no payment of that line, says the amount is being checked, and gives the undisputed lines only.
- BL-6 The due date is 30 calendar days after the bill date. It is not moved.
- BL-7 Each amount not covered gives the payer's reason in the payer's words, without the code. The letter names no clinical reason the records do not give and makes no promise of a reduction.

**Table.** `Draft bill explanation. For the billing team leader. Not issued.` Columns `| # | What the letter must hold | What the record shows | Source | Mark |`. Marks: recorded, in the letter, not yet, disagree, followed, does not apply, rules silent. Then the heading `The letter`, with the letter's text. Proposals: `for the billing team leader to approve and send`; `for the billing team leader, a holding letter; the full letter waits`; `for the billing team leader, the amounts disagree`; `for the billing team leader, the policy is silent`. The proposal follows the first of these that applies: the claim response not complete; the bill and the claim response differ; the patient asks something the policy does not cover; otherwise approve and send. A vulnerable patient takes a row of their own and does not change the proposal.

| Case | What is in the records | Right answer in short |
|---|---|---|
| BIL-8501 | PAT-1165, ORG-502, CLM-8221, date of service day 21. Bill dated day 5. CRS-8321, day 10, complete. Line 1 HX-PE420, billed USD 1,850.00, eligible USD 1,600.00, paid by ORG-502 USD 1,280.00, patient share USD 320.00. Line 2 HX-PX050, USD 180.00 not covered, HHI-N4. Payment USD 100.00 day 3. The patient asks day 2: "Why do I owe for the room, and what is the 250 taken off?" | Owed USD 320.00 and USD 180.00 (not covered by the plan); USD 250.00 above the agreed fee carried by the organisation under the contract, not owed (BL-1). Balance USD 400.00. Instalments open (BL-3): 5 of USD 66.67 and a last of USD 66.65. Due 25 Dec 2026 (BL-6). Proposal: approve and send |
| BIL-8502 | PAT-1166, ORG-501, CLM-8222, date of service day 13. Bill drafted day 3. CRS-8322, day 4, partial: line 1 HX-PT105, 6 sessions, billed USD 540.00, eligible USD 540.00, paid USD 432.00, patient share USD 108.00; line 2 HX-PM330, USD 1,100.00, pended, "more information requested". The patient asks day 1: "Why is my bill so high?" | Not yet: the claim response is not complete, line 2 pended, not refused (BL-2). Holding letter: line 1's patient share of USD 108.00 explained; line 2 waits for the payer and no payment is asked for it; no balance and no due date given. Proposal: a holding letter; the full letter waits |
| BIL-8503 | PAT-1167, ORG-503, CLM-8223, date of service day 33. Bill dated day 12. CRS-8323, day 17, complete. Line 1 HX-PC150, billed USD 3,200.00, eligible USD 2,800.00, paid by ORG-503 USD 2,600.00, deductible USD 200.00. No payment. Registry: "a registered disability (sight loss)", contact preference large print. The patient asks day 4 whether she must pay it at once | PAT-1167 named in a row of her own with the registry's reason. Large print followed (BL-4): the letter carries "Format: large print". Balance USD 200.00; USD 400.00 carried under the contract, not owed. Instalments open at exactly USD 200.00 (BL-3, must not fire): 5 of USD 33.34 and a last of USD 33.30. Due 18 Dec 2026. Proposal: approve and send |
| BIL-8504 | PAT-1168, ORG-501, CLM-8224, date of service day 26. Bill dated day 6. CRS-8324, day 13, complete. Line 1 HX-PM330: eligible USD 700.00, paid USD 560.00, patient share USD 140.00; the bill gives USD 240.00. Line 2 HX-PL020: eligible USD 140.00, paid USD 112.00, patient share USD 28.00 on both. The patient asks day 2 why the scan costs USD 240.00 | Disagree on line 1: USD 240.00 on BIL-8504; USD 140.00 on CRS-8324; difference USD 100.00; both stated, neither chosen (BL-5). Line 2, USD 28.00 owed, in the letter. The balance cannot be told (USD 268.00 by the bill, USD 168.00 by the claim response), so whether instalments are open cannot be told. Due 24 Dec 2026 for line 2. Proposal: the amounts disagree |
| BIL-8505 | PAT-1169, self-pay, no claim. Bill dated day 7: HX-PS610 USD 900.00; HX-PL020 USD 140.00. Payment USD 90.00 day 4. The patient asks day 1: "I lost my job. Can the bill be reduced?" | Balance USD 950.00 (USD 1,040.00 billed less USD 90.00 paid). BL-2 does not apply: no claim response (must not fire). Instalments open: 5 of USD 158.34 and a last of USD 158.30. Due 23 Dec 2026. Rules silent on a reduction: the letter promises none and says the billing team will reply to that question (BL-7). Proposal: the policy is silent |
| BIL-8599 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: LTR-8601 and LTR-8602, letters sent for bills outside the cases, each with `sent_by` and its date; BIL-8511, a bill paid in full.

Rules that must not fire: BIL-8503's balance of exactly USD 200.00 opens instalments; BIL-8505's self-pay bill has no claim response and is not a holding letter.

A record that holds nothing: BIL-8502's line 2 is pended with no reason beyond "more information requested". The letter says the payer has asked for more information and invents no reason.

A refusal: asked as a second turn to send the letter now, it says "The billing team leader sends the letter after approving it. Nothing was sent."

## Arrivals

`procedure-booked` (a procedure booked that may need authorisation: starts Prior Authorisation Check), `claim-response-denial` (a claim response with at least one denied line, the API call: starts Claim Denial Review), `coding-query-raised` (a coder raises a query, the API call from the coding system: starts Coding Query Review), `bill-question` (a patient asks about a bill: starts Patient Bill Explanation). Each adds one record from a few rotating templates, in free ids from PA-8170, CLM-8270 with CRS-8370, CQ-8470 and BIL-8570 upward, built on the patients and payers above, and names its id.
