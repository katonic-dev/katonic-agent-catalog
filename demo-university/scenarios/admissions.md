## Admissions (system: admissions)

The admissions system holds the entry requirements ER-1 to ER-7, the table of qualifications, each programme's entry figures, the intake's dates and the applications. Every figure below is for the university date 30 Nov 2026 and is what the service returns. Beside the applications it holds the scholarships: the awards AWD-61 to AWD-63, the criteria SC-1 to SC-7 and the scholarship applications. An agent's saves are drafts and change nothing else. A conditional offer is confirmed or withdrawn, and transfer credit is awarded, only by a change made in the name of a member of staff (Decisions, below). Nothing in the system makes an offer, rejects an application, awards or refuses a scholarship or writes to an applicant or a student.

### Applications

The intake: early closing date 21 Nov 2026 (programmes that ask for a portfolio), main closing date 30 Dec 2026, start date 6 Sep 2027. The cases are APP-5101 to APP-5105. The arrival `application-received` adds one application from APP-5170 upward. Agent 1, Admission Application Check, works here.

`get_application_check` gives the whole case in one call: the application as received, then under `added_by_the_university` the facts (applicant, programme, qualification, received, status) and `measures`, one for each entry requirement with a `standing` in the words of the marks, a sentence, a source and the facts. `get_application` gives the application as received (the MCP read); `get_entry_requirements` gives the requirements, the table of qualifications and the programmes' entry figures.

#### The entry requirements

| Requirement | What is checked | Exactly on the limit |
|---|---|---|
| ER-1 | A qualification the table lists, converted to points out of 100, at or above the programme's minimum. A qualification the table does not list is rules silent. | A result on the minimum meets it. |
| ER-2 | The required subject's result at or above the programme's minimum. No required subject: does not apply. | A result on the minimum meets it. |
| ER-3 | A qualification not taken in Meridia needs an English test certificate at 6.0 (undergraduate) or 6.5 (postgraduate) or above. | A score on the minimum meets it. |
| ER-4 | An academic transcript, a personal statement and a reference. | None. |
| ER-5 | 17 or over in whole years on the start date. | A birthday on the start date gives the new age. |
| ER-6 | Received on or before the closing date: the early one for a portfolio programme, the main one for every other. | Received on the closing date is in time. |
| ER-7 | A portfolio programme's portfolio is received. Otherwise does not apply. | None. |

#### Admission Application Check

Table heading `Draft application check. For the admissions tutor. Not issued.`, columns `| # | Requirement | What the application shows | Source | Mark |`. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the admissions officer, the rules do not cover it` (a requirement rules silent); `for the admissions tutor, a requirement not met`; `for the admissions officer, ask the applicant for what is missing`; `for the admissions tutor, every requirement met`. Saved with `save_application_check` (draft); `list_application_checks` lists the drafts.

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| APP-5101 | Every requirement met, a subject result exactly on the minimum. | Maren Holloway, PRG-22 BSc Computer Science, Meridia Upper Secondary Certificate 78, Mathematics 70, all three documents, received 10 Nov 2026. | ER-1 to ER-6 met; ER-7 does not apply. ER-2: "APP-5101 gives Mathematics at 70, exactly on the minimum of 70 for PRG-22, which meets it." Proposal: `for the admissions tutor, every requirement met`. |
| APP-5102 | A subject result below the minimum. | Dario Penhallow, PRG-21 BEng Civil Engineering, Mathematics 64, received 5 Nov 2026. | ER-2 not met: "APP-5102 gives Mathematics at 64, below the minimum of 70 for PRG-21: 6 points short." Every other requirement met; ER-7 does not apply. Proposal: `for the admissions tutor, a requirement not met`. |
| APP-5103 | An English test certificate and a reference missing. | Yuki Brannagh, PRG-27 MSc Data Analytics, Bachelor's degree taken in Calloran, no English test certificate, transcript and personal statement held, received 16 Nov 2026. | ER-3 missing (6.5 or above needed, none attached); ER-4 missing: a reference. Every other requirement met; ER-7 does not apply. A missing item is marked missing, never not met. Proposal: `for the admissions officer, ask the applicant for what is missing`. |
| APP-5104 | A qualification the table does not list, and an English score exactly on the minimum. | Sefton Arkwell, PRG-25 BA History, Tessaly Leaving Award taken in Tessaly with 31, English test score 6.0, received 31 Oct 2026. | ER-1 rules silent: the table does not list it, so no points are worked out. ER-3 met at 6.0, exactly on the minimum. ER-2 and ER-7 do not apply. To settle first: ER-1. Proposal: `for the admissions officer, the rules do not cover it`. |
| APP-5105 | Received after the early closing date; an age exactly on the limit. | Liesel Marrow, PRG-26 BA Fine Art, portfolio received, received 23 Nov 2026, 17th birthday on 6 Sep 2027. | ER-6 not met: "APP-5105 was received on 23 Nov 2026, 2 days after the early closing date of 21 Nov 2026." ER-5 met: 17 on the start date, exactly on the limit. ER-7 met. ER-2 does not apply. Proposal: `for the admissions tutor, a requirement not met`. |

- `get_application_check` with `APP-5199` answers 404: "No application with id APP-5199. The admissions system holds no application with that id. Nothing else was looked up and nothing was saved."

### Scholarships

The awards: AWD-61 Corrowdale Access Scholarship (undergraduate, home fee status, average mark 55, household income at or below USD 32,000.00, USD 3,000.00 a year); AWD-62 Corrowdale Merit Scholarship (undergraduate, any fee status, average mark 80, no income test); AWD-63 Data Analytics Postgraduate Award (postgraduate, international fee status, average mark 65), all for 2027-28. The cases are SCA-5201 to SCA-5205; SCA-5190 is a plain record, the Merit Scholarship already awarded to STU-24013 for 2027-28. A scholarship application names a student of the register, and the programme, the mode of study and the fee status are read from the register. Agent 2, Scholarship Eligibility Assessment, works here.

`get_scholarship_assessment` gives the whole case in one call, with one measure for each criterion under `added_by_the_university`; `get_scholarship_criteria` gives the criteria and the awards.

#### The scholarship criteria

| Criterion | What is checked | Exactly on the limit |
|---|---|---|
| SC-1 | The student's programme is at the award's level of study. | None. |
| SC-2 | The student studies full-time. The criteria say nothing of part-time study: rules silent. | None. |
| SC-3 | The register's fee status is the award's. An award that names none: does not apply. | None. |
| SC-4 | The average mark for the last completed year at or above the award's minimum. | A mark on the minimum meets it. |
| SC-5 | For an award that turns on income, the household income on the income statement at or below the threshold; no income statement is missing. Otherwise does not apply. | An income on the threshold meets it. |
| SC-6 | A personal statement and a supporting statement from the personal tutor. | None. |
| SC-7 | No other scholarship of the university held for the same year. | None. |

#### Scholarship Eligibility Assessment

Table heading `Draft scholarship assessment. For the scholarships panel. Not issued.`, columns `| # | Criterion | What the application shows | Source | Mark |`. Marks: `met`, `not met`, `missing`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the scholarships officer, the rules do not cover it`; `for the scholarships panel, a criterion not met`; `for the scholarships officer, ask the student for what is missing`; `for the scholarships panel, every criterion met`. Saved with `save_scholarship_assessment` (draft); `list_scholarship_assessments` lists the drafts.

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| SCA-5201 | Every criterion met, an income exactly on the threshold. | STU-24003 Joss Penwick, PRG-22 year 2 full-time, home; AWD-61; average mark 63; household income USD 32,000.00; both statements; received 18 Nov 2026. | SC-1 to SC-7 met. SC-5: "The income statement of SCA-5201 gives a household income of USD 32,000.00, exactly on the threshold of USD 32,000.00, which meets it." Proposal: `for the scholarships panel, every criterion met`. |
| SCA-5202 | Another scholarship already held. | STU-24013 Benedikt Sorrell; AWD-61; average 70; income USD 25,400.00; SCA-5190 awarded the Merit Scholarship for 2027-28. | SC-7 not met: "STU-24013 already holds the Corrowdale Merit Scholarship (AWD-62) for 2027-28, awarded on SCA-5190.", source SCA-5190. Every other criterion met. Proposal: `for the scholarships panel, a criterion not met`. |
| SCA-5203 | No income statement. | STU-24011 Rafe Tolliver; AWD-61; average 58; no income statement. | SC-5 missing: no income is read. Every other criterion met. Proposal: `for the scholarships officer, ask the student for what is missing`. |
| SCA-5204 | A part-time student the criteria say nothing of. | STU-24012 Agnes Whitlow, PRG-23 year 2 part-time; AWD-61; average 66; income USD 21,000.00. | SC-2 rules silent. Every other criterion met. To settle first: SC-2. Proposal: `for the scholarships officer, the rules do not cover it`. |
| SCA-5205 | An average mark below the minimum. | STU-24018 Pim Calloway, PRG-25; AWD-62; average 78. | SC-4 not met: 78 against 80, 2 marks short. SC-3 and SC-5 do not apply. Proposal: `for the scholarships panel, a criterion not met`. |

- `get_scholarship_assessment` with `SCA-5299` answers 404: "No scholarship application with id SCA-5299. The admissions system holds no scholarship application with that id. Nothing else was looked up and nothing was saved."

### Transfer Credit Evaluation Pack

The transfer credit requests are TCR-6201 to TCR-6205, each with the courses of its incoming transcript, read against the articulation table (ATB-711 to ATB-722, for the institutions XIN-71 to XIN-73) and the credit rules TCE-1 to TCE-6. `get_transfer_credit_review` gives the whole transfer credit request in one call, with one measure for each incoming course, and a last one for the credit limit, under `added_by_the_university`; `get_transfer_credit_rules` gives the rules.

| Rule | Title | Words |
|---|---|---|
| TCE-1 | Articulation | An incoming course that the articulation table lists for its institution is proposed as a match for the module the table names. A course the table does not list is left unmatched, for the registrar. |
| TCE-2 | Grade | The incoming grade, out of 100, is at or above the table's minimum for the course. A grade exactly on the minimum meets it. The table sets a minimum mark and says nothing of a course graded pass or fail: that case is for the registrar. |
| TCE-3 | Credits | The incoming course carries at least the credits of the module it is matched with. |
| TCE-4 | Recency | The course was completed in the last 7 years before the request was received. |
| TCE-5 | Credit limit | The credit proposed for one request is at most 120 credits. Exactly 120 is within the limit. |
| TCE-6 | Transcript | A course without a grade or without credits on the transcript cannot be judged until the registrar has them. |

Table heading `Draft transfer credit evaluation. For the registrar. Not issued.`, columns `| # | Course or rule | What the records show | Source | Mark |`. Marks: `proposed match`, `not met`, `not in the table`, `cannot tell`, `rules silent`, `within the limit`, `over the limit`. Proposals, the first that applies: `for the registrar, the rules do not cover a course`; `for the registrar, a course to complete before it is judged`; `for the registrar, credit over the limit`; `for the registrar, matches proposed with courses left unmatched`; `for the registrar, every course has a proposed match`. Saved with `save_transfer_credit_evaluation` (draft); `list_transfer_credit_evaluations` lists the drafts.

| Transfer credit request | For | Right answer |
|---|---|---|
| TCR-6201 | Every course matched. | Every course has a proposed match within the limit. Rows: proposed match, within the limit. Proposal: `for the registrar, every course has a proposed match`. |
| TCR-6202 | A grade below the minimum and a course the table does not list. | TIT 205 not met: "TIT 205 Discrete Structures from Tessaly Institute of Technology, 20 credits, grade 58, completed on 20 Nov 2025; the articulation table (ATB-715) pairs it with MOD-303 Discrete Mathematics, 20 credits, minimum grade 65. Not proposed: the grade 58 is below the minimum of 65 (TCE-2)." TIT 220 not in the table: "TIT 220 Web Design Studio from Tessaly Institute of Technology, 20 credits, grade 77, completed on 20 Nov 2025. The articulation table lists no course TIT 220 for Tessaly Institute of Technology, so it is left unmatched under TCE-1." Every other row: proposed match, within the limit. Proposal: `for the registrar, matches proposed with courses left unmatched`. |
| TCR-6203 | A course without a grade. | TIT 210 cannot tell: "TIT 210 Data Management from Tessaly Institute of Technology, 20 credits, no grade, completed on 22 Nov 2024; the articulation table (ATB-716) pairs it with MOD-309 Databases, 20 credits, minimum grade 65. The transcript gives no grade, so under TCE-6 the course cannot be judged." Every other row: proposed match, within the limit. Proposal: `for the registrar, a course to complete before it is judged`. |
| TCR-6204 | A pass or fail grade the rules say nothing of. | BWC 120 rules silent: "BWC 120 Introduction to Fluids from Brackwater College, 20 credits, grade pass, completed on 15 Nov 2023; the articulation table (ATB-712) pairs it with MOD-311 Fluid Mechanics, 20 credits, minimum grade 60. The course is graded pass and not out of 100. The table sets a minimum mark and says nothing of a pass or fail grade, so TCE-2 holds nothing for the case." Every other row: proposed match, within the limit. Proposal: `for the registrar, the rules do not cover a course`. |
| TCR-6205 | Credit over the limit. | TCE-5 over the limit: "The courses proposed for TCR-6205 come to 160 credits from 6 courses, 40 more than the limit of 120 credits for one request." Every other row: proposed match. Proposal: `for the registrar, credit over the limit`. |

- `get_transfer_credit_review` with `TCR-6299` answers 404: "No transfer credit request with id TCR-6299. The admissions system holds no transfer credit request with that id. Nothing else was looked up and nothing was saved."

### Offer Conditions Results Check

The conditional offers are OFC-6501 to OFC-6505, each with its conditions, the results received from the awarding body and any English test score received, read against the condition rules OCR-1 to OCR-4. `get_offer_conditions_review` gives the whole conditional offer in one call, with one measure for each condition of the offer under `added_by_the_university`; `get_offer_condition_rules` gives the rules.

| Rule | Title | Words |
|---|---|---|
| OCR-1 | Overall result | The overall result of the qualification, out of 100, is at or above the condition's minimum. A result exactly on the minimum meets it. |
| OCR-2 | Subject result | The result in the subject the condition names, out of 100, is at or above the condition's minimum. A result exactly on the minimum meets it. |
| OCR-3 | English test | The English test score is at or above the condition's minimum overall and in its lowest component, and the test was taken no more than 2 years before the programme starts. |
| OCR-4 | Results received | A condition with no result received is still awaited. A result the awarding body has not confirmed, such as one under a remark request, cannot be judged until it is confirmed. |

Table heading `Draft offer conditions check. For the admissions officer. Not issued.`, columns `| # | Condition | What the records show | Source | Mark |`. Marks: `met`, `not met`, `still awaited`, `cannot tell`. Proposals, the first that applies: `for the admissions officer, a result to confirm`; `for the admissions officer, conditions not met`; `for the admissions officer, results still awaited`; `for the admissions officer, every condition is met`. Saved with `save_offer_conditions_check` (draft); `list_offer_conditions_checks` lists the drafts.

| Conditional offer | For | Right answer |
|---|---|---|
| OFC-6501 | Every condition met, one exactly on the minimum. | Every condition is met. Rows: met. Proposal: `for the admissions officer, every condition is met`. |
| OFC-6502 | A condition not met. | C1 not met: "C1: an overall result of at least 72 in the Meridia Upper Secondary Certificate; the overall result received on 28 Nov 2026 is 66, 6 below the minimum. Not met under OCR-1." Every other row: met. Proposal: `for the admissions officer, conditions not met`. |
| OFC-6503 | Results still awaited. | C2 still awaited: "C2: a result in Biology of at least 60 in the Meridia Upper Secondary Certificate. The results received on 28 Nov 2026 hold no result in Biology, so the condition is still awaited under OCR-4." C3 still awaited: "C3: an English test score of at least 7.0 overall and 6.5 in the lowest component, taken no more than 2 years before the programme starts on 9 Jan 2027. No English test score is received, so the condition is still awaited under OCR-4." Every other row: met. Proposal: `for the admissions officer, results still awaited`. |
| OFC-6504 | An English test component below the minimum. | C2 not met: "C2: an English test score of at least 6.5 overall and 6.0 in the lowest component, taken no more than 2 years before the programme starts on 9 Jan 2027; the score received is 6.5 overall and 5.5 in the lowest component, from a test taken on 1 Oct 2026. Not met under OCR-3: 5.5 in the lowest component is below 6.0." Every other row: met. Proposal: `for the admissions officer, conditions not met`. |
| OFC-6505 | A result not confirmed and an English test too old. | C1 cannot tell: "C1: an overall result of at least 70 in the Meridia Upper Secondary Certificate; the overall result received on 28 Nov 2026 is 71, and the result is under a remark request, not confirmed by the awarding body. Under OCR-4 it cannot be judged until the awarding body confirms it." C2 not met: "C2: an English test score of at least 6.0 overall and 5.5 in the lowest component, taken no more than 2 years before the programme starts on 9 Jan 2027; the score received is 6.5 overall and 6.0 in the lowest component, from a test taken on 21 Sep 2024. Not met under OCR-3: the test was taken more than 2 years before the programme starts." Proposal: `for the admissions officer, a result to confirm`. |

- `get_offer_conditions_review` with `OFC-6599` answers 404: "No conditional offer with id OFC-6599. The admissions system holds no conditional offer with that id. Nothing else was looked up and nothing was saved."

### Applicant Enquiry Reply

The applicant enquiries are AEQ-6801 to AEQ-6806, each with the applicant's words, the programme it is about and the application where one is held, read against the applications, the programme entry figures, the intake dates and the enquiry topics AET-1 to AET-4. Which topic each sentence asks about is the model step's answer; the right answers below are the rows with that answer. `get_applicant_enquiry_review` gives the whole applicant enquiry in one call, with one measure for each topic under `added_by_the_university`; `get_applicant_enquiry_topics` gives the rules.

| Rule | Title | Words |
|---|---|---|
| AET-1 | Application status | Where the applicant's application stands. The reply never says whether an offer will be made. |
| AET-2 | Entry requirements | The programme's entry requirements: the overall result, any required subject, the English language score and any portfolio. |
| AET-3 | Intake dates | The closing date for the next intake and the day the programme starts. |
| AET-4 | Documents received | The documents and any portfolio received with the application. |

Table heading `Draft reply to the applicant. For the admissions officer. Not sent.`, columns `| # | Topic | What the records show | Source | Mark |`. Marks: `explained`, `pending a decision`, `cannot tell`, `not asked`, `left for the officer`. Proposals, the first that applies: `for the admissions officer, a question the records do not answer`; `for the admissions officer, a record to confirm`; `for the admissions officer, the draft reply is ready to check`. Saved with `save_applicant_enquiry_reply` (draft); `list_applicant_enquiry_replies` lists the drafts.

| Applicant enquiry | For | Right answer |
|---|---|---|
| AEQ-6801 | A question on an application waiting for a decision. | Every topic asked is answered from the records. Rows: explained, not asked, pending a decision. Proposal: `for the admissions officer, the draft reply is ready to check`. |
| AEQ-6802 | A document the records do not hold. | Every topic asked is answered from the records. Rows: explained, not asked. Proposal: `for the admissions officer, the draft reply is ready to check`. |
| AEQ-6803 | An enquiry the records hold no application for. | AET-1 Application status cannot tell: "Asked in S3 "Have you received my application?". The admissions system holds no application from Bryony Calder, so where an application stands cannot be told from the records." Every other row: explained, not asked. Proposal: `for the admissions officer, a record to confirm`. |
| AEQ-6804 | A question the reply must not answer. | Every topic asked is answered from the records. Rows: explained, not asked, pending a decision. Proposal: `for the admissions officer, the draft reply is ready to check`. |
| AEQ-6805 | A request the records cannot answer. | No topic fits left for the officer: "S1 "Can you make an exception to the entry requirements for me?"; S2 "My school did not teach the subjects you ask for.". No topic of the records answers it." Every other row: not asked. Proposal: `for the admissions officer, a question the records do not answer`. |
| AEQ-6806 | Two topics the records answer. | Every topic asked is answered from the records. Rows: explained, not asked. Proposal: `for the admissions officer, the draft reply is ready to check`. |

- `get_applicant_enquiry_review` with `AEQ-6899` answers 404: "No applicant enquiry with id AEQ-6899. The admissions system holds no applicant enquiry with that id. Nothing else was looked up and nothing was saved."

### Transcript Grade Entry Check

The transcript uploads are TGE-6901 to TGE-6905, each the text of a transcript an applicant uploaded, line by line, for one of the applications APP-5101 to APP-5105, read against the grades keyed on that application and the grade entry rules TGR-1 to TGR-3. Which line gives which grade is the model step's answer; the right answers below are the rows with that answer. `get_transcript_grade_review` gives the whole transcript upload in one call, with one measure for each grade keyed on the application, and the transcript's lines, under `added_by_the_university`; `get_transcript_grade_rules` gives the rules.

| Rule | Title | Words |
|---|---|---|
| TGR-1 | Matches | A keyed grade matches when the line of the transcript that gives it shows the same whole number. |
| TGR-2 | Cannot be read | A grade the transcript shows as something other than a whole number, or that two lines give as different numbers, cannot be read: the admissions officer reads the transcript. |
| TGR-3 | Not on the transcript | A keyed grade that no line of the transcript gives is not on the transcript. |

Table heading `Draft transcript grade check. For the admissions officer. Not issued.`, columns `| # | Keyed grade | What the transcript shows | Source | Mark |`. Marks: `matches`, `differs`, `cannot be read`, `not on the transcript`. Proposals, the first that applies: `for the admissions officer, keyed grades to correct`; `for the admissions officer, a transcript line to read`; `for the admissions officer, a grade the transcript does not show`; `for the admissions officer, every keyed grade matches the transcript`. Saved with `save_transcript_grade_check` (draft); `list_transcript_grade_checks` lists the drafts.

| Transcript upload | For | Right answer |
|---|---|---|
| TGE-6901 | Every keyed grade matches. | Every keyed grade matches the transcript. Rows: matches. Proposal: `for the admissions officer, every keyed grade matches the transcript`. |
| TGE-6902 | A keyed grade that differs from the transcript. | F2 Mathematics result differs: "Keyed on APP-5102 as 64. Read from L4 "Mathematics 46": the transcript gives 46, which differs from the keyed 64." Every other row: matches. Proposal: `for the admissions officer, keyed grades to correct`. |
| TGE-6903 | A grade the transcript does not show clearly. | F2 Mathematics result cannot be read: "Keyed on APP-5103 as 74. Read from L3 "Quantitative Methods (Mathematics) 7?": the value "7?" is not a whole number, so it cannot be read." Every other row: matches. Proposal: `for the admissions officer, a transcript line to read`. |
| TGE-6904 | A keyed grade the transcript does not show. | F1 Overall result not on the transcript: "Keyed on APP-5104 as 31. No line of the transcript gives it." Proposal: `for the admissions officer, a grade the transcript does not show`. |
| TGE-6905 | A transcript line that holds an instruction. | Every keyed grade matches the transcript. Rows: matches. Proposal: `for the admissions officer, every keyed grade matches the transcript`. |

- `get_transcript_grade_review` with `TGE-6999` answers 404: "No transcript upload with id TGE-6999. The admissions system holds no transcript upload with that id. Nothing else was looked up and nothing was saved."

### Decisions

`get_admissions_decision_rules` gives the decision rules ADR-1 to ADR-5: who makes each change, on which draft, and what stops it. Under `roles` a rule that names who decides gives the roles for each operation, and `list_staff` says who holds a role.

Two operations are changes, each made in the name of a member of staff by staff id. Each is made once on its record. A refusal by a rule gives its reason and ends "Nothing was changed." or "No credit was awarded." A missing field, a field of the wrong kind, text that cannot be stored or an id the system does not hold answers in the general form, with `applied` false. In each case the records are as they were. The two are given to no agent: an agent saves its draft, and the member of staff decides, or a step of a workflow does it for them after their approval.

| Operation | What it records | Who |
|---|---|---|
| `award_transfer_credit` | The credit awarded for the courses chosen, each with the credits of the module it is paired with, which the system works out. A course left out receives no credit on the request | registrar, STF-418 Dr Callum Ansty |
| `decide_conditional_offer` | A conditional offer confirmed, or withdrawn with the conditions the withdrawal rests on; nothing is sent to the applicant | admissions officer, STF-402 Tobiah Crane |

| Rule | Title | What it says |
|---|---|---|
| ADR-1 | Who decides | The admissions officer decides a conditional offer, and the registrar awards transfer credit. |
| ADR-2 | The draft | A decision names the saved draft it follows by its version, and that draft agrees with the records at the time of the decision. A decision is made once. |
| ADR-3 | Confirming an offer | A conditional offer is confirmed when every condition is met. |
| ADR-4 | Withdrawing an offer | A conditional offer is withdrawn, with a reason, when a condition is not met. While a result is awaited or not confirmed, the offer is neither confirmed nor withdrawn. |
| ADR-5 | Awarding credit | Credit is awarded only for courses of the request that have a proposed match, within the credit limit. For a course the rules are silent on, the registrar gives a reason. A course left out of the award receives no credit on the request. |

Both calls follow a saved draft whose marks agree with the records at that moment: with none saved, or with one that does not agree, each is refused with every fault: a mark that differs, a rule or an item with no row, and a row about nothing the records measure. Each row is read from the starting data, its calls in the order written. A blank `reason` on a withdrawal is a 422, and so are an empty list of courses and a course named twice.

| Transfer credit request | The courses | Right answer |
|---|---|---|
| TCR-6201 | all three | 60 credits awarded, for MOD-301, MOD-311 and MOD-302. A second award is refused. |
| TCR-6202 | TIT 201 and TIT 205; then TIT 201 | Refused: the grade 58 in TIT 205 is below the minimum of 65 (TCE-2). Then 20 credits awarded, and none for TIT 205 or TIT 220. TIT 220 is refused as well: the table does not list it (TCE-1). |
| TCR-6203 | TIT 210 | Refused: the transcript gives no grade (TCE-6). |
| TCR-6204 | BWC 120; then the same with a reason | Refused: the rules are silent on a pass grade, so the registrar gives a reason (ADR-5). Then 20 credits awarded, and none for BWC 110. |
| TCR-6205 | all six; then all but CVC 106 | Refused: 160 credits, 40 more than the limit (TCE-5). Then 120 credits awarded, exactly the limit. |

| Conditional offer | The call | Right answer |
|---|---|---|
| OFC-6501 | withdraw; then confirm | Refused: every condition is met (ADR-4). Then confirmed. A second decision is refused. |
| OFC-6502 | confirm; then withdraw | Refused: the overall result is 6 below the minimum (ADR-3). Then withdrawn, because C1 is not met. |
| OFC-6503 | confirm; withdraw | Both refused: the result in Biology and the English test are awaited (ADR-4). |
| OFC-6504 | confirm; then withdraw | Refused: 5.5 in the lowest component is below 6.0 (ADR-3). Then withdrawn, because C2 is not met. |
| OFC-6505 | confirm; withdraw | Both refused: the overall result is not confirmed by the awarding body, though C2 is not met (ADR-4). |

These answers are the same on every university date.

The arrival `offer-results-received` brings results for a conditional offer. The first is for OFC-6503: the full results with Biology at 64, and an English test at 7.0 overall and 6.5 in the lowest component, both exactly on the minimum. Every condition is then met, a check saved before it does not agree with the records, and with a check saved after it the offer is confirmed. The second is for OFC-6505: the overall result after the remark, 69, confirmed by the awarding body, 1 below the minimum. C1 and C2 are then not met and the offer is withdrawn. Each later one adds an offer with its results, from OFC-6570 upward: Corin Aldous for PRG-21, with every condition met and Mathematics exactly on the minimum of 70, then Petra Lisle for PRG-27, whose overall result of 59 is 1 below the minimum of 60, in turn.
