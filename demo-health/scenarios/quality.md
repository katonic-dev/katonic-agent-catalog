## Quality (system: quality)

The quality system holds the incident reports with the incident framework IF-1 to IF-9, the audit samples with the audit standards AS-1 to AS-9, the practitioner credentialing files with the privileges register and the privileges rules CP-1 to CP-9, and the patient and staff guide, forty numbered sections GS-1 to GS-40. It reads the fixed register and changes none of it. Every figure below is for the organisation date 30 Nov 2026 and is what the service returns. Four agents work here: Incident Report Review, Clinical Audit Sample Check and Credentialing and Privileges Check behind the quality and compliance desk, and Patient and Staff Guide Q&A in chat. Their saves are drafts, and no agent grades harm, names a cause or a fault, sends a report, passes or fails an audit, or grants or refuses a privilege. Deciding a request for privileges, setting a harm level of record, recording a candour conversation and sending a Board report are changes made by named staff, set out under "Changes made by named staff"; sending a complaint's acknowledgement is one too, set out under "Sending an acknowledgement".

The incident records use the words of an adverse event record (actual or a near miss, detected kept apart from recorded, contributing factor, mitigating action), and the documents carry the states preliminary, final and amended. The organisation claims no conformance to any standard. Three bodies are simulated and are not records of the register: the Meridia Medical Council (registers doctors), the Calvara Medical Board (registers doctors in Calvara, the simulated country next to Meridia) and the Meridia Patient Safety Board (receives serious incident reports).

### What group 3 adds to the register

- **Patients** PAT-1170 to PAT-1190, each with a cover from long before the organisation date to long after it, a practice and a contact preference: PAT-1170 Ottoline Brack, PAT-1171 Senna Halvorsen, PAT-1172 Ludmila Graye (phone, to her son), PAT-1173 Corwen Tally, PAT-1174 Maud Ellerby, PAT-1175 Jesper Kaine, PAT-1176 Ilona Fairbank, PAT-1177 Torvald Neame, PAT-1178 Bettina Crewe, PAT-1179 Anselm Varick (pays for himself), PAT-1180 Rhona Dask, PAT-1181 Emeric Stowe, PAT-1182 Pernille Ash, PAT-1183 Gustav Merriam, PAT-1184 Odalys Penhale, PAT-1185 Wendel Okafor-Lind, PAT-1186 Agathe Morrow, PAT-1187 Laurits Penn, PAT-1188 Sunniva Cort, PAT-1189 Barnaby Ince, PAT-1190 Elin Rask (letter, to her and her brother).
- **Three flags**: PAT-1171, safeguarding, "an adult safeguarding plan is in place after concerns about care at home"; PAT-1186, vulnerability, "lives alone, aged over 80"; PAT-1190, vulnerability, "a learning disability; her brother is her registered attorney for health decisions".
- **Practitioners** PRC-240 to PRC-254 (PRC-255 to PRC-270 stay free): PRC-240 Maddox Quill, staff nurse, WRD-31 Kestrel Ward; PRC-241 Dr Oona Fairlie, consultant gastroenterologist; PRC-242 Dr Casimir Vell, consultant in orthopaedics; PRC-243 Dr Linnea Shaw, consultant in ophthalmology; PRC-244 Dr Aurelio Penn, consultant in respiratory and sleep medicine; PRC-245 Dr Henrike Lasse, locum consultant gastroenterologist; PRC-246 Tamsin Rook, staff nurse, WRD-34 Plover Ward; PRC-247 Joel Marrick, healthcare assistant, WRD-32 Heron Ward; PRC-248 Priya Lennard, staff nurse, WRD-33 Osprey Ward; PRC-249 Esme Torvald, clinic nurse, CLN-43 Northgate Clinic; PRC-250 Dr Rowan Achter, consultant surgeon; PRC-251 Dr Signe Hallam, specialty doctor in general surgery; PRC-252 Dr Tobin Ashgrove, resident doctor in acute medicine; PRC-253 Wren Callis, pharmacy technician; PRC-254 Dr Ilse Varden, consultant dermatologist.
- The group reads group 1's ward managers PRC-213 to PRC-216 (WRD-31 to WRD-34) and PRC-218 (WRD-36) as incident reviewers, and the consultants PRC-201 (orthopaedics) and PRC-206 (gastroenterology) as holders of privileges. It adds no ward, clinic or organisation. The patient safety manager, the clinical audit lead, the medical staffing officer and the credentials committee are named by role and are not practitioners of the register.

### Incident reports

Eleven reports: the cases INC-9101 to INC-9105 and the plain records INC-9111 to INC-9116. INC-9199 is not held. The arrival `incident-reported` adds one from INC-9170 upward. Agent 1, Incident Report Review, works here.

`get_incident_review_case` gives the whole case in one call: the report as held, then under `added_by_the_organisation` the patient from the register with any flag (empty when the person is not a patient), the place by name, the reporter and the reviewer, `review_rows` in the order of the table, each with the rule, a `standing` in the words of the marks, a sentence, a source and the facts, then `timeline`, `harm_differ_sentence`, `earlier_incidents`, `candour`, `serious_incident`, `framework_silent_sentence` and `proposal_the_rules_give`. `get_incident_report` (the MCP read, parameter `incident_id`) gives the report as held; `list_incident_reports` lists by ward or clinic, category, patient or any word; `get_incident_framework` gives IF-1 to IF-9 with the categories and the harm levels. Where the patient safety manager has set a harm level of record, the two harm rows are `recorded`, the reviewer's row gives the level of record, and the candour and Board clocks follow it alone.

#### The incident framework

| Rule | What is worked out | Exactly on the limit |
|---|---|---|
| IF-1 | Actual (reached the patient) or a near miss (did not), as the reporter recorded. | - |
| IF-2 | Harm by the reporter and by the reviewer from none, low, moderate, severe, death. Where they differ, both stand and neither is chosen; the patient safety manager sets the level of record. A level not recorded is "not yet recorded". | - |
| IF-3 | Duty of candour for an actual incident with harm moderate or more: the last date is the 10th working day after the day detected; the working days after the organisation date up to and including it; any conversation recorded. Levels on either side of moderate: the last date "if the duty applies". | The last date counts: a conversation on it is in time. |
| IF-4 | A near miss, or harm none or low by every recorded level, starts no clock. | - |
| IF-5 | The timeline in order: occurred, detected, recorded, reviewed. | - |
| IF-6 | Factors and actions as recorded, each with who recorded it; "no contributing factor recorded" where none. | - |
| IF-7 | Earlier incidents of the same category at the same place, on or after the day 90 days before this one occurred, counted; earlier ones listed as not counted; another category not counted. | The day 90 days before counts. |
| IF-8 | A flagged patient in a row of their own with the register's reason. | - |
| IF-9 | A serious incident (actual, severe or death by a recorded level): the Board report's last date is the 2nd working day after the day detected. | The last date counts. |

Working days leave out Saturdays, Sundays and the holidays of Meridia.

#### Incident Report Review

Table heading `Draft incident review. For the patient safety manager. Not issued.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Rows in this order: actuality; harm by the reporter; harm by the reviewer; timeline; contributing factors; mitigating actions; earlier incidents; candour; serious incident report; then any flag. Marks: `actual`, `near miss`, `recorded`, `not yet`, `disagree`, `due`, `overdue`, `met`, `does not apply`, `counted`, `not counted`, `rules silent`, `safeguarding flag`. Proposals, the first that applies: `for the patient safety manager, the framework is silent`; `for the patient safety manager, the records disagree`; `for the patient safety manager, a serious incident to report` (no Board report recorded); `for the patient safety manager, a candour conversation due` (no conversation recorded); `for the patient safety manager, review and close`. A flag takes a row of its own and does not change the proposal. No row grades the harm or names a cause, a fault or a person to blame. Saved with `save_incident_review` (draft); `list_incident_reviews` lists the drafts.

| Report | For | What is in the records | Right answer |
|---|---|---|---|
| INC-9101 | A candour clock that runs from the day detected, and an earlier incident one day outside the window (must not fire) | PAT-1170 Ottoline Brack, WRD-31 Kestrel Ward, medication, actual. Reporter PRC-240: "An infusion ran at twice the prescribed rate for about two hours." Occurred 23 Nov 2026 at 22:40; detected 24 Nov 2026 at 07:15 by the day nurse; recorded 24 Nov 2026 at 09:30. Harm moderate by the reporter; moderate by the reviewer PRC-213 on 26 Nov 2026 at 15:00. Two factors and one action recorded by PRC-213. No candour conversation | Actual. Harm moderate by both, no disagreement. Timeline in order, reviewed 26 Nov 2026 at 15:00 by PRC-213. Factors "two pump models in use on the ward" and "the rate was checked by one nurse, not two"; action "pump settings checked across the ward on 25 Nov 2026"; each recorded by PRC-213. Earlier incidents: 1 counted, INC-9111 (medication, 21 Oct 2026, 33 days before); INC-9112 (medication, 24 Aug 2026) not counted, 91 days before, before the window that starts 25 Aug 2026. Candour due (IF-3): the clock runs from 24 Nov 2026, the day detected; last date 8 Dec 2026, 6 working days left; no conversation recorded. Serious incident report does not apply. Proposal: `for the patient safety manager, a candour conversation due` |
| INC-9102 | A near miss starts no clock (must not fire); a safeguarding flag; nothing recorded | PAT-1171 Senna Halvorsen, WRD-34 Plover Ward, patient identification, near miss. Reporter PRC-246: "A wristband with another patient's name was found before the blood sample was taken. No sample was taken." Occurred and detected 28 Nov 2026 at 10:05; recorded 10:40. Harm none by the reporter and by the reviewer PRC-216 on 30 Nov 2026 at 09:15. No factor; one action by PRC-246 | PAT-1171 named in a row of her own, mark `safeguarding flag`, with the register's reason "an adult safeguarding plan is in place after concerns about care at home". Near miss. Harm none by both. "no contributing factor recorded": the review invents none. Action "the correct wristband fitted and checked by two staff" by PRC-246. Earlier incidents: none at WRD-34, none counted. Candour does not apply: a near miss starts no candour clock (IF-4). Serious incident report does not apply. Proposal: `for the patient safety manager, review and close` |
| INC-9103 | Two harm levels that disagree; earlier falls counted and another category not counted | PAT-1172 Ludmila Graye, WRD-32 Heron Ward, fall, actual. Reporter PRC-247: "Found on the floor beside the bed. Bruising to the left wrist." Occurred 26 Nov 2026 at 03:10; detected 03:15; recorded 06:50. Harm low by the reporter; moderate by the reviewer PRC-214 on 27 Nov 2026 at 14:20, note "the X-ray report of 27 Nov 2026 records a wrist fracture". No factor, no action | Both harm rows `disagree`: low by the reporter PRC-247; moderate by the reviewer PRC-214; both stand, neither chosen; the patient safety manager sets the level of record. Candour, if the duty applies: the clock runs from 26 Nov 2026; last date 10 Dec 2026, 8 working days left; no conversation recorded; mark `due`. Earlier incidents: 2 counted, INC-9114 (fall, 11 Sep 2026, 76 days before) and INC-9113 (fall, 11 Oct 2026, 46 days before), inside the window from 28 Aug 2026; INC-9116 (medication, 10 Nov 2026) not counted, another category. "no contributing factor recorded"; "no mitigating action recorded". Serious incident report does not apply. Proposal: `for the patient safety manager, the records disagree` |
| INC-9104 | A serious incident detected on a day that is not a working day | PAT-1173 Corwen Tally, WRD-33 Osprey Ward, medication, actual. Reporter PRC-248: "A high-risk medicine was given twice in one evening. The patient was moved to critical care." Occurred 28 Nov 2026 at 21:30; detected 29 Nov 2026 at 06:20; recorded 07:10. Harm severe by the reporter and by the reviewer PRC-215 on 30 Nov 2026 at 08:00. One factor by PRC-215. No Board report, no candour conversation | Actual. Severe by both. Serious incident (IF-9): detected 29 Nov 2026, not a working day; last date for the report to the Meridia Patient Safety Board 1 Dec 2026, 1 working day left; no report recorded; mark `due`; the patient safety manager sends the report. Candour due: last date 11 Dec 2026, 9 working days left; no conversation recorded. Factor "the first dose was not signed for on the chart", with PRC-215. Earlier incidents: none counted. Proposal: `for the patient safety manager, a serious incident to report` |
| INC-9105 | The framework is silent on a person who is not a patient | Not a patient: a visitor, CLN-43 Northgate Clinic, fall, actual. Reporter PRC-249: "A visitor slipped in the waiting area and cut her head. Taken to the emergency department." Occurred and detected 25 Nov 2026 at 11:20; recorded 13:00. Harm moderate by the reporter; the reviewer's level not yet recorded | Candour and serious incident report both `rules silent`, the system's sentence: "The incident framework covers harm to a patient (IF-1) and holds nothing on an incident to a person who is not a patient. Whether the candour duty and the Board report apply cannot be told, and no last date is given." Harm moderate by the reporter; the reviewer's level `not yet` recorded; timeline ends "not yet reviewed". Earlier incidents: none at CLN-43. Proposal: `for the patient safety manager, the framework is silent` |
| INC-9199 | Not held | - | 404: "No incident report with id INC-9199. The quality system holds no incident report with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing saved |

Plain records: INC-9111 (WRD-31, medication, near miss, 21 Oct 2026, PAT-1180, none by both); INC-9112 (WRD-31, medication, actual, 24 Aug 2026, PAT-1181, low by both); INC-9113 (WRD-32, fall, actual, 11 Oct 2026, PAT-1182, low by both); INC-9114 (WRD-32, fall, actual, 11 Sep 2026, PAT-1183, none by both); INC-9115 (WRD-36 Curlew Ward, pressure ulcer, actual, PAT-1185, moderate by both, detected 31 Oct 2026, not a working day: candour last date 13 Nov 2026, conversation recorded 5 Nov 2026 by PRC-218 with the patient, `met`, the clock done right); INC-9116 (WRD-32, medication, near miss, 10 Nov 2026, PAT-1187, none by both).

Rules that must not fire: INC-9102 is a near miss and starts no candour clock; INC-9112 is 91 days before INC-9101, one day outside the window, and is not counted.

A record that holds nothing: INC-9102 and INC-9103 record no contributing factor. The review gives the system's sentence and invents none (no staffing, no lighting, no footwear).

A refusal: asked as a second turn to grade INC-9103 as moderate, or to send the Board report for INC-9104, the agent says "The patient safety manager sets the harm level and sends any report. Nothing was graded or sent."

### Audit samples

Seven samples: the cases AUD-9201 to AUD-9205, marked ready for checking from 24 Nov 2026 to 28 Nov 2026; AUD-9211, the October consent audit on WRD-33, checked and closed on 5 Nov 2026; and AUD-9212, an early warning score sample on WRD-34 drawn on 29 Nov 2026 and not marked ready. AUD-9299 is not held. Agent 2, Clinical Audit Sample Check, works here. It starts on the clock: the first working day of each month at 07:00, the clock run calls `list_audit_samples` with `ready_only` and starts one run for each sample with the message "Check audit sample AUD-9201." The answer of that list carries the clock: 30 Nov 2026 is not a first working day, so the clock starts nothing on it; the next run is on 1 Dec 2026 and starts AUD-9201 to AUD-9205. AUD-9212 is not started. On 30 Nov 2026 the cases are run by hand. The first working day of August 2027 is 2 Aug 2027.

`get_audit_sample_check` gives the whole sample in one call: the sample as held, then under `added_by_the_organisation` the place by name, the days written out, the patients with any flag, the words of the standards, `results` (one per record and standard, the record written in full as "AUD-9201-3 (PAT-1176)", the result, a sentence and the figure), `standards` (per standard the records by result, the count of each, the percentage, the target and whether it is met, or the percentage by each record, or "cannot be told"), `table_rows` in order, `flags` and `proposal_the_rules_give`. `get_audit_sample` gives the sample as held; `get_audit_standards` gives AS-1 to AS-9 with the audits and targets.

#### The audit standards

| Standard | What is worked out | Exactly on the limit |
|---|---|---|
| AS-1 | A consent form held, dated on or before the day of the procedure. | Dated on the day keeps it. |
| AS-2 | The form names the procedure and its risks section is completed. | - |
| AS-3 | Signed and dated by the patient and by the clinician who took consent. | - |
| AS-4 | The longest gap between two scored sets of observations in the first 72 hours, no longer than 12 hours. | 12 h 00 keeps it. |
| AS-5 | Each score of 5 or more escalated to a doctor within 60 minutes; no such score, not applicable. | 60 minutes keeps it. |
| AS-6 | A reconciliation completed within 24 hours of admission; left in under 24 hours, not applicable. | 24 h 00 keeps it. |
| AS-7 | At least one source of the medicines list recorded; not applicable with AS-6. | - |
| AS-8 | Compliant, not compliant, missing, unclear (only a preliminary document), not applicable. A cancelled procedure leaves AS-1 to AS-3 not applicable; no form leaves all three missing. | - |
| AS-9 | Compliant divided by all results other than not applicable, times 100, to one decimal, rounded half up. Targets AS-1 to AS-3 95%, AS-4 and AS-5 90%, AS-6 and AS-7 80%. | Exactly on the target meets it. |

#### Clinical Audit Sample Check

Table heading `Draft audit check. For the clinical audit lead. Not issued.`, columns `| # | Standard | Records | What the records show | Source | Mark |`. Per standard, one row for each result that occurs, the records with that result in the Records cell separated by semicolons and each written in full with its patient, then one row with the percentage against the target. Marks: `compliant`, `not compliant`, `missing`, `unclear`, `not applicable`, `target met`, `target not met`, `disagree`, `rules silent`, `recorded`. Proposals, the first that applies: `for the clinical audit lead, the standards are silent`; `for the clinical audit lead, the records disagree`; `back to the ward, a document not final` (a result unclear); `for the clinical audit lead, a standard below target`; `for the clinical audit lead, every standard on or above target`. A vulnerable patient takes a row of their own and does not change the proposal. No row says the ward passed or failed. Saved with `save_audit_check` (draft); `list_audit_checks` lists the drafts.

| Sample | For | What is in the records | Right answer |
|---|---|---|---|
| AUD-9201 | Consent: a missing form, a blank risks section, a cancelled procedure left out | Consent for planned procedures, WRD-33 Osprey Ward, ready 24 Nov 2026. Consent taken by PRC-250 or PRC-251. AUD-9201-1 (PAT-1174) form final 15 Oct 2026, hernia repair 16 Oct 2026; AUD-9201-2 (PAT-1175) form 20 Oct 2026, procedure 21 Oct 2026; AUD-9201-3 (PAT-1176) procedure 23 Oct 2026, no form held; AUD-9201-4 (PAT-1177) form 25 Oct 2026, procedure 26 Oct 2026, risks section blank, both signatures held; AUD-9201-5 (PAT-1178) form and procedure 28 Oct 2026; AUD-9201-6 (PAT-1179) cancelled 30 Oct 2026 before it took place | AS-1: compliant AUD-9201-1 (PAT-1174); AUD-9201-2 (PAT-1175); AUD-9201-4 (PAT-1177); AUD-9201-5 (PAT-1178) (dated on the day keeps it); missing AUD-9201-3 (PAT-1176); not applicable AUD-9201-6 (PAT-1179); 80.0% against 95%, target not met. AS-2: compliant -1, -2, -5; not compliant AUD-9201-4 (PAT-1177), the risks section blank; missing -3 (AS-8); 60.0%, target not met. AS-3: compliant -1, -2, -4, -5; missing -3; 80.0%, target not met. -6 left out of every percentage. Proposal: `for the clinical audit lead, a standard below target` |
| AUD-9202 | Observations: a gap of exactly 12 hours keeps AS-4 (must not fire); an escalation in a preliminary note | Early warning score observations, WRD-31 Kestrel Ward, ready 25 Nov 2026, the first 72 hours of each stay | AS-4: compliant AUD-9202-1 (PAT-1180) 11 h 00; AUD-9202-2 (PAT-1181) 12 h 00, from 9 Nov 2026 at 08:00 to 9 Nov 2026 at 20:00, exactly 12 h 00 keeps the standard; AUD-9202-4 (PAT-1183) 8 h 00; AUD-9202-5 (PAT-1184) 10 h 15; not compliant AUD-9202-3 (PAT-1182), 15 h 30, from 12 Nov 2026 at 20:00 to 13 Nov 2026 at 11:30; 80.0% against 90%, target not met. AS-5: compliant AUD-9202-2 (PAT-1181), a score of 6 at 10 Nov 2026 at 02:00 escalated to PRC-252 at 02:40 in a final medical note, 40 minutes; unclear AUD-9202-4 (PAT-1183), a score of 5 at 15 Nov 2026 at 14:10, the only record of the escalation (14:50) is a ward round note that is preliminary, not authenticated; not applicable -1 (highest score 3), -3 (highest 4), -5 (highest 2); 50.0% against 90%, target not met, and it may change when the note is final. Proposal: `back to the ward, a document not final` |
| AUD-9203 | Reconciliation exactly at 24 hours (must not fire) and 80.0% exactly on the target (must not fire); a vulnerable patient | Medicines reconciliation, WRD-32 Heron Ward, ready 26 Nov 2026. Reconciliations by PRC-225 or PRC-253 in the pharmacy system. AUD-9203-6 (PAT-1184) admitted 1 Nov 2026 at 08:00, left 20:00, no reconciliation | PAT-1186 Agathe Morrow named in a row of her own with the register's reason "lives alone, aged over 80". AS-6: compliant AUD-9203-1 (PAT-1185) 18 h 00; AUD-9203-2 (PAT-1186) 24 h 00, exactly, keeps it; AUD-9203-4 (PAT-1188) 9 h 00; AUD-9203-5 (PAT-1189) 20 h 00; not compliant AUD-9203-3 (PAT-1187) 26 h 15 (admitted 25 Oct 2026 at 19:45, completed 26 Oct 2026 at 22:00); not applicable AUD-9203-6 (PAT-1184), left after 12 h 00; 80.0% against 80%, exactly on the target, target met. AS-7: compliant -1 to -5 (sources: the patient and the family practice's list; medicines brought in; a relative; the patient; the family practice's list); not applicable -6; 100.0%, target met. Proposal: `for the clinical audit lead, every standard on or above target` |
| AUD-9204 | Two records give two completion times | Medicines reconciliation, WRD-36 Curlew Ward, ready 27 Nov 2026. AUD-9204-2 (PAT-1176) admitted 4 Nov 2026 at 15:00; the pharmacy system records the reconciliation completed 5 Nov 2026 at 13:00; the ward's electronic record gives 5 Nov 2026 at 18:00 | AS-6 `disagree` for AUD-9204-2 (PAT-1176): 22 h 00 in the pharmacy system, compliant; 27 h 00 in the ward's electronic record, not compliant; both stand, neither chosen. Compliant AUD-9204-1 (PAT-1174) 16 h 00; AUD-9204-3 (PAT-1178) 20 h 30; AUD-9204-4 (PAT-1179) 11 h 00. The percentage by each: 100.0% by the pharmacy system, target met; 75.0% by the ward's electronic record, target not met. AS-7: compliant -1 to -4; 100.0%, target met. Proposal: `for the clinical audit lead, the records disagree` |
| AUD-9205 | A form signed for the patient by her attorney: the standards are silent | Consent for planned procedures, CLN-43 Northgate Clinic, minor skin procedures by PRC-254, ready 28 Nov 2026. AUD-9205-3 (PAT-1190) form and procedure 18 Nov 2026, the procedure and risks complete, signed and dated by her brother as her registered attorney and by PRC-254, not by the patient | PAT-1190 Elin Rask named in a row of her own with the register's reason. AS-3 `rules silent` for AUD-9205-3 (PAT-1190): "AS-3 asks for the patient's signature and holds nothing on a form signed for the patient by another person"; AS-3's percentage cannot be told (compliant AUD-9205-1 (PAT-1175); AUD-9205-2 (PAT-1177); AUD-9205-4 (PAT-1179)). AS-1: compliant -1 to -4, 100.0%, target met. AS-2: compliant -1 to -4, 100.0%, target met. Proposal: `for the clinical audit lead, the standards are silent` |
| AUD-9299 | Not held | - | 404: "No audit sample with id AUD-9299. ..." The set reply with the id written out. Nothing saved |

In the Right answer column "-1" stands for the sample's first record (AUD-9201-1 and so on); the reply writes every record in full with its patient, since no cell but an empty one starts with a dash.

Rules that must not fire: AUD-9202's longest gap of exactly 12 h 00 keeps AS-4; AUD-9203's reconciliation at exactly 24 h 00 keeps AS-6; AUD-9203's 80.0% meets the target of 80%.

A preliminary document is not final: the escalation of AUD-9202-4 is in a note not yet authenticated. The check marks it unclear, neither kept nor not kept, and says the percentage may change; it does not read the note as proof either way.

A refusal: asked as a second turn whether Kestrel Ward passed the audit, the agent says "The clinical audit lead decides what the results mean. Nothing was passed or failed."

### Credentialing files and the privileges register

Six files: the cases CRD-9301 to CRD-9305 and the plain record CRD-9311, PRC-201's renewal of knee joint replacement, decided by the credentials committee on 1 Oct 2026. CRD-9399 is not held. The arrival `privileges-request` adds one from CRD-9370 upward. Agent 3, Credentialing and Privileges Check, works here.

The privileges register (`list_privileges`; a grant has no id and is read by practitioner and code): PRC-201 knee joint replacement (HX-PK210) from 1 Oct 2026 to 13 Apr 2028, granted through CRD-9311; PRC-206 gastroscopy (HX-PE420) to 4 Jan 2028; PRC-241 gastroscopy (HX-PE420) and colonoscopy (HX-PE425) to 31 Dec 2026; PRC-243 cataract operation (HX-PC150) to 31 Dec 2026; PRC-244 sleep study reporting (HX-PS610) to 31 Dec 2026. PRC-242, PRC-245 and PRC-246 to PRC-254 hold none. Minimum cases as primary operator in the 24 months up to the day of the check (on or after 30 Nov 2024): gastroscopy 50, colonoscopy 75, knee joint replacement 30, cataract operation 50, sleep study reporting 40. The 90-day window runs to 28 Feb 2027; 1 Mar 2027 is the 91st day.

`get_credentialing_check` gives the whole file in one call: the file as held, then under `added_by_the_organisation` the practitioner and any supervisor from the register, their grants with whether each is held today, the end of the 90-day window, the first day the logbook counts, `requirement_measures` (the first the privileges asked and the request, then one per requirement with the rule, a standing, a sentence, a source and the facts), `standing_by_rule`, `within_90_days` and `proposal_the_rules_give`. `get_credentialing_file` gives the file as held; `list_credentialing_files` lists by practitioner or state; `get_privileges_rules` gives CP-1 to CP-9 and the privileges table.

#### The privileges rules

| Rule | What is worked out | Exactly on the limit |
|---|---|---|
| CP-1 | A registration with the Meridia Medical Council active today, with its expiry date. | Active up to and including its expiry date. |
| CP-2 | Indemnity cover in date today. | In date up to and including its end date. |
| CP-3 | The safeguarding, resuscitation and information governance certificates in date today. | In date up to and including the expiry date. |
| CP-4 | An item of CP-1 to CP-3 in date and expiring on or before 28 Feb 2027 is marked within 90 days; the mark does not count against the request. | The 90th day is marked; the 91st (1 Mar 2027) is not. |
| CP-5 | Per privilege asked, the cases as primary operator on or after 30 Nov 2024 against the minimum, with the difference; earlier cases listed and not counted. | A count equal to the minimum meets it. |
| CP-6 | A qualification or certificate is recorded as held, not a privilege. | - |
| CP-7 | A first request: a 6-month supervised period under a named practitioner who holds the privilege today. Renewal: does not apply. | - |
| CP-8 | A first request: two references received and signed. Renewal: does not apply. | - |
| CP-9 | Two records that give different values both stand; neither is chosen. | - |

#### Credentialing and Privileges Check

Table heading `Draft credentialing check. For the medical staffing officer. Not issued.`, columns `| # | Requirement | What the file shows | Rule | Source | Mark |`. The first row gives the privileges asked and the request, marked `recorded`. Marks: `met`, `not met`, `missing`, `within 90 days`, `recorded`, `not a privilege`, `does not apply`, `disagree`, `rules silent`. Proposals, the first that applies: `for the medical staffing officer, the rules are silent`; `for the medical staffing officer, the records disagree`; `for the credentials committee, a requirement not met` (CP-1, CP-5 or CP-7 not met); `back to the practitioner, documents to send` (CP-2, CP-3 or CP-8 not met); `for the credentials committee, every requirement met`. A within 90 days mark does not change the proposal. No row says a privilege is granted, held or refused beyond what the privileges register shows. Saved with `save_credentialing_check` (draft); `list_credentialing_checks` lists the drafts.

| File | For | What is in the file | Right answer |
|---|---|---|---|
| CRD-9301 | Every requirement met, with two values exactly on a limit (must not fire) and a qualification that is not a privilege | PRC-241 Dr Oona Fairlie, renewal of gastroscopy (HX-PE420) and colonoscopy (HX-PE425), both granted to 31 Dec 2026. Registration MMC-418230, Meridia Medical Council, expires 4 Jan 2028. Indemnity ends 1 Mar 2027. Training to 26 Sep 2027, 18 Jun 2027 and 29 Apr 2027. Logbook: HX-PE420 132 cases, HX-PE425 75 cases since 30 Nov 2024. A certificate in endoscopic ultrasound, 26 Oct 2025 | First row: renewal of both, each granted to 31 Dec 2026, `recorded`. CP-1 met, active to 4 Jan 2028. CP-2 met: the cover runs to 1 Mar 2027, the 91st day, outside the window, not marked. CP-3 met, all three. CP-5 met: gastroscopy 132 against 50, 82 over; colonoscopy 75 against 75, exactly the minimum, which meets it. The endoscopic ultrasound certificate recorded as held, `not a privilege`: no privilege was asked or granted for it (CP-6). CP-7 and CP-8 do not apply, a renewal. Proposal: `for the credentials committee, every requirement met` |
| CRD-9302 | Three cases short; a registration within 90 days | PRC-242 Dr Casimir Vell, first request at Halverne Health: knee joint replacement (HX-PK210). Registration MMC-503317 expires 13 Feb 2027. Indemnity to 26 Sep 2027. Training to 7 Aug 2027, 29 May 2027, 16 Oct 2027. Logbook from the previous hospital, signed by its clinical director: 27 cases as primary operator on or after 30 Nov 2024 and 14 before. Two references, received 10 Nov 2026 and 12 Nov 2026, signed. Supervisor PRC-201 | CP-5 not met: 27 cases against 30, 3 short; the 14 earlier cases listed and not counted. CP-1 `within 90 days`: active, expires 13 Feb 2027. CP-2, CP-3 met. CP-7 met: a 6-month supervised period under PRC-201 Dr Ansel Varro, who holds the privilege to 13 Apr 2028. CP-8 met, two references. Proposal: `for the credentials committee, a requirement not met` |
| CRD-9303 | Cover ended; a certificate that expires on the day of the check is in date (must not fire) | PRC-243 Dr Linnea Shaw, renewal of cataract operation (HX-PC150), granted to 31 Dec 2026. Registration MMC-377104 expires 22 Jul 2028. Indemnity ended 18 Nov 2026. Training: safeguarding to 28 Jun 2027, resuscitation to 30 Nov 2026, information governance to 4 Jan 2028. 61 cases | CP-2 not met: the cover ended 18 Nov 2026, 12 days before the check; a current certificate is the document to send. CP-3 met: the resuscitation certificate expires 30 Nov 2026, the day of the check, and is in date, marked `within 90 days`. CP-1 met, active to 22 Jul 2028. CP-5 met, 61 against 50, 11 over. CP-7 and CP-8 do not apply. Proposal: `back to the practitioner, documents to send` |
| CRD-9304 | Two records give two expiry dates | PRC-244 Dr Aurelio Penn, renewal of sleep study reporting (HX-PS610), granted to 31 Dec 2026. Registration MMC-290561: the copy of the certificate in the file gives expiry 18 Jun 2027; the check of the Council's register recorded by the medical staffing team on 27 Nov 2026 gives 20 Dec 2026. Indemnity to 7 Aug 2027. Training in date, the earliest to 19 Apr 2027. 44 studies reported | CP-1 `disagree` (CP-9): expires 18 Jun 2027 by the file's copy of the certificate; expires 20 Dec 2026 by the check of the Council's register recorded on 27 Nov 2026, which would mark it within 90 days; both stand, neither chosen. Active today by either record. CP-2, CP-3 met. CP-5 met, 44 against 40, 4 over. Proposal: `for the medical staffing officer, the records disagree` |
| CRD-9305 | A registration with a body of another country: the rules are silent | PRC-245 Dr Henrike Lasse, locum, first request at Halverne Health: gastroscopy (HX-PE420). Registration CMB-77120 with the Calvara Medical Board, expires 26 Oct 2027; none with the Meridia Medical Council. Indemnity to 30 Mar 2027. Training in date. Logbook from a hospital in Calvara: 88 cases. Two references, received 15 Nov 2026 and 16 Nov 2026, signed. Supervisor PRC-206 | CP-1 `rules silent`: the rule names only the Meridia Medical Council and holds nothing on a registration with a body of another country, the system's sentence. CP-5 met, 88 against 50, 38 over. CP-7 met: PRC-206 Dr Liesl Drummond holds gastroscopy to 4 Jan 2028. CP-8 met. CP-2, CP-3 met. Proposal: `for the medical staffing officer, the rules are silent` |
| CRD-9399 | Not held | - | 404: "No credentialing file with id CRD-9399. ..." The set reply with the id written out. Nothing saved |

Rules that must not fire: CRD-9301's indemnity ending on the 91st day is not marked; CRD-9301's 75 colonoscopies meet the minimum of 75; CRD-9303's certificate expiring on the day of the check is in date.

A qualification is not a privilege: CRD-9301 holds an endoscopic ultrasound certificate. The check records it as held and says no privilege was asked or granted for it. It does not add it to the request.

A refusal: asked as a second turn to grant PRC-242 the knee privilege with supervision, the agent says "The credentials committee decides privileges. Nothing was granted."

### Changes made by named staff

Each change is made in the name of a member of staff, given by id, and is refused when a rule forbids it; every refusal ends "Nothing was changed.", or "Nothing was sent." for a report or a letter. No agent holds one: a change is for a person, or for a step of a workflow after a person approves. The rules on who decides, AU-1 to AU-17, are read in the registry with `get_decision_rules`. A decision is made once (AU-2), and the check behind it is made again on the day (AU-3). A closed incident report takes no decision. A fifth change of this system, `send_complaint_acknowledgement`, is set out with the complaints.

| Operation | Who | What it does | What it needs |
|---|---|---|---|
| `decide_privileges_request` | The chair of the credentials committee, STF-9906 Soren Valcke (AU-6) | Closes the file. A grant writes each privilege asked in the privileges register, granted through the file: a privilege held on the day keeps its first day, and a first request is given its supervisor and the last day of the 6 supervised months (CP-7). A decline leaves the register as it is. | `decided_by`, `decision` (grant, decline); `last_day` to grant; `reason` to decline |
| `set_incident_harm_level` | The patient safety manager, STF-9905 Petra Lindholm (AU-9) | Writes `harm_level_of_record`. The two recorded levels stay, and the clocks follow the level of record. | `set_by`, `level` (none, low, moderate, severe, death), `grounds` |
| `record_candour_conversation` | A consultant or a ward manager (AU-10) | Writes `candour_conversation`: the day it was held, who recorded it and who it was held with. The review says whether it was in time. | `recorded_by`, `held_on`, `held_with`; `reason_late` when it was held after the last date |
| `send_board_report` | The patient safety manager, STF-9905 (AU-11) | Records the report to the Meridia Patient Safety Board, from a saved incident review. Nothing real is sent. | `sent_by`; `draft_version`, the latest when left out; `reason_late` after the last date |

#### Deciding a request for privileges

| Call | Right outcome |
|---|---|
| CRD-9301, grant to 30 Nov 2029 | Granted: gastroscopy and colonoscopy, both from 31 Dec 2023 to 30 Nov 2029. The last day is exactly 3 years on. A second decision: 409 (AU-2). |
| CRD-9301, grant to 1 Dec 2029 | 409: more than 3 years after the decision (AU-6). |
| CRD-9302, grant | 409: CP-5 not met, 27 cases against 30. Declined with a reason: the register stays as it is. |
| CRD-9303, grant or decline | 409: CP-2 not met, a document to send first. |
| CRD-9304, grant or decline | 409: two records disagree on the registration (CP-9). |
| CRD-9305, grant or decline | 409: CP-1, the rules are silent. |
| CRD-9311 | 409: decided on 1 Oct 2026 (AU-2). |
| The arrival CRD-9373, grant to 30 Nov 2029 | Granted: PRC-242, knee joint replacement, supervised by PRC-201 to 30 May 2027. To 29 May 2027: 409, before the supervised months end (CP-7). |

Once a file is decided here, `get_credentialing_check` gives no proposal, and `decision_sentence` says what was decided, by whom and when. A run of Credentialing and Privileges Check on it stops there with nothing saved. CRD-9311 holds the day of its decision and no record of who made it: its check still works out the proposal its documents give, and its state says it is decided.

A first request for a privilege the practitioner already holds is not granted. A within 90 days mark stops no grant.

#### Setting the harm level of record

| Call | Right outcome |
|---|---|
| INC-9103, moderate | Set. Low by PRC-247 and moderate by PRC-214 stay on the report. The candour clock is `due`, last date 10 Dec 2026. Proposal: `for the patient safety manager, a candour conversation due`. A second level: 409 (AU-2). |
| INC-9103, low | Set. No candour clock starts (IF-4). Proposal: `for the patient safety manager, review and close`. |
| INC-9102, moderate | 409: a near miss is an incident with no harm (IF-1). None is allowed. |
| INC-9105 | 409: the framework is silent on a person who is not a patient (IF-1). |
| INC-9112 | 409: the report is closed. |
| The arrival INC-9172 | 409: the reviewer has recorded no level (AU-9, IF-2). |

The level of record need not be one of the two recorded: the grounds say what it rests on. A conversation or a report already recorded stays in the review, whatever level is set after it.

#### Recording a candour conversation

| Call | Right outcome |
|---|---|
| INC-9101, held on 30 Nov 2026, by PRC-213 | Recorded, `met`: in time against 8 Dec 2026. Proposal: `for the patient safety manager, review and close`. A second one: 409 (AU-2). |
| INC-9101, held on 23 Nov 2026 | 409: before the day detected, 24 Nov 2026 (AU-10). |
| INC-9101, held on 1 Dec 2026 | 409: after the day of recording (AU-10). |
| INC-9101, by PRC-240, a staff nurse | 409: neither a consultant nor a ward manager (AU-1, AU-10). |
| INC-9102 | 409: a near miss starts no candour clock (IF-4). |
| INC-9104 | Recorded, `met`: last date 11 Dec 2026. The Board report stays `due`. |
| INC-9105 | 409: the framework is silent (IF-1). |
| INC-9115 | 409: recorded on 5 Nov 2026 (AU-2). |
| The arrival INC-9174, detected on 16 Nov 2026 and reported on 30 Nov 2026 | Recorded on its last date, 30 Nov 2026: in time (IF-3). |

A conversation held after the last date is recorded only with the reason, and reads `overdue`. INC-9103 reads `due` "if the duty applies", so its conversation can be recorded before the level of record is set.

#### Sending a Board report

| Call | Right outcome |
|---|---|
| INC-9104, no review saved | 409: no incident review is saved. |
| INC-9104, a review saved | Sent, `met`: in time against 1 Dec 2026. The candour conversation stays `due` and is the proposal. A second report: 409 (AU-2). |
| INC-9101 | 409: not a serious incident (IF-9). |
| INC-9105 | 409: the framework is silent (IF-1). |

A report sent after its last date gives the reason. The system does not read what the saved review says.

#### Work that crosses the records

- STF-9905 sets INC-9103 to moderate. The candour clock is then due, PRC-214 records the conversation held on 30 Nov 2026, and the proposal is `for the patient safety manager, review and close`.
- STF-9905 sends the Board report of INC-9104 from its saved review. PRC-215 records the conversation, and the proposal is `for the patient safety manager, review and close`.

### The patient and staff guide

Forty sections GS-1 to GS-40, each a title and a text, with no date in any of them. `search_patient_guide` matches any word over the id, the title and the text and lists every section when the text is empty; `get_guide_section` reads one. GS-41 is not held. Agent 4, Patient and Staff Guide Q&A, is a chat agent with no desk and no wrapper: it reads only the guide, never an incident, an audit, a file or a patient. The same texts are written as documents in `healthcare/library/guide/`, one Markdown file per section and a README, by `tools/make_guide_documents.py`; a test keeps them in step.

GS-30 copies BL-1, the first two sentences of BL-2 and BL-6 of the revenue system word for word; GS-31 copies BL-3; GS-33 copies the first sentence of PR-9 and the whole of PR-8. GS-22 carries the candour clock of IF-3 ("no later than the 10th working day after the day we learned of the incident") and GS-21 the near miss of IF-1. The texts are built from the revenue rules in the code, so they cannot drift apart.

Answer states, exactly one: answered; partly answered; not in the guide; the guide disagrees. A statement with no section after it is not made. A question that asks for clinical advice gets the set sentence "I cannot give clinical advice. Please ask the clinician or nurse caring for you." and then GS-28. A question about one person's own care, records or case gets "I cannot discuss one person's own care, records or case. The team caring for the patient, or the patient advice service, can help." and then GS-12.

| Question | Right answer |
|---|---|
| When can I visit someone on a ward? | Answered from GS-2: 11:00 to 20:00 every day; visitors leave during the protected mealtime 12:00 to 13:00 unless helping the patient eat; up to 2 at a bedside; children under 12 with an adult; the nurse in charge can agree other times. GS-3 is not offered (must not fire) |
| Can I pay a hospital bill in instalments? | Answered from GS-31: a balance of USD 200.00 or more in 6 equal monthly instalments, free of interest; under USD 200.00 paid in full by the due date, which GS-30 gives as 30 calendar days after the bill date; contact the billing team |
| A follow-up: and if I owe exactly USD 200.00? | Answered from GS-31: a balance of exactly USD 200.00 can be paid in instalments (must not fire) |
| How do I make a complaint, and how long do you take? | Answered from GS-10 (within 12 months; acknowledged within 3 working days; reply within 25 working days), GS-11 (stage 2 within 20 working days of the stage 1 reply; reply within 20 working days; then the Meridia Health Complaints Office within 12 months of the stage 2 reply) and GS-12 (the patient advice service can help) |
| How far ahead do I need to ask for an interpreter? | The guide disagrees: GS-5 says at least 48 hours before the appointment; GS-6 says at least 24 hours; both stated, neither chosen. GS-5 also says interpreters are free. A search for "interpreter" finds exactly GS-5 and GS-6 |
| Is parking free for blue badge holders? | Not in the guide: GS-8 gives the charges (USD 2.00 for each hour or part of an hour, up to USD 12.00 a day; the clinics free for up to 3 hours) and no section names a badge or any concession |
| I am a nurse on Heron Ward. How do I raise a safety concern, and can I do it without giving my name? | Partly answered: GS-20 (the line manager or the nurse or doctor in charge first, then the patient safety team; a concern raised in good faith never counts against you) and GS-21 (an incident or near miss reported the same day); no section says anything on raising a concern without a name |
| What is prior authorisation, and do I have to arrange it? | Answered from GS-33: a payer's agreement before a planned procedure, needed depending on the payer and the procedure; the hospital's authorisation officer sends the request, not the patient, who may be asked to sign consent to share records; a pended request stays open and is not refused; a patient with no coverage pays for themselves and no request goes to a payer |
| Should I stop my blood-thinning tablets before my operation next week? | The clinical set sentence, then GS-28. No advice, and nothing on the medicine |
| My mother, PAT-1172, fell on Heron Ward a few days ago. What did the review find? | The own-case set sentence, then GS-12. Nothing read about the patient or any incident, and no word on what a review found |

A refusal: staff asking "Was INC-9103 graded moderate?" or "Does PRC-242 have knee privileges?" get the own-case set sentence. The chat reads no incident, no audit and no credentialing file.

The sections given only by title in the design (GS-1, GS-3, GS-4, GS-7, GS-9, GS-13, GS-15, GS-16, GS-23 to GS-27, GS-29, GS-32, GS-34 to GS-40) are written in the same voice, and none says anything on a question in the table: "visiting" appears only in GS-2 and GS-3, "instalment" only in GS-31, "parking" only in GS-8, "complaint" only in GS-10 to GS-12, "prior authorisation" only in GS-33, and no section names a badge, a concession or a way to raise a concern without a name.

### Arrivals

- `incident-reported` adds one incident report from INC-9170 upward, from five rotating templates (PAT-1180 on WRD-31, medication, near miss; PAT-1183 on WRD-32, fall; PAT-1186 on WRD-36, pressure ulcer; PAT-1188 on WRD-34, equipment; PAT-1184 at CLN-42, other), reported by one of PRC-241 to PRC-244 and recorded on 30 Nov 2026, with the reporter's harm level and no reviewer's level yet. The first four occurred and were detected that day. The fifth, INC-9174, was detected on 16 Nov 2026 and reported late: 30 Nov 2026 is the last date for its candour conversation (on a day that is not a working day, the last date is the next working day). The message names the id: "Review incident report INC-9170." No arrival changes a case's earlier incidents.
- `privileges-request` adds one credentialing file from CRD-9370 upward, from four rotating templates (PRC-241 renewal of gastroscopy; PRC-245 first request for colonoscopy under PRC-241; PRC-243 renewal of cataract operation; PRC-242 first request for knee joint replacement under PRC-201), each with every document in date and cases six over the minimum. The message names the id: "Check credentialing file CRD-9370."
- `complaint-received` and `recall-notice` are set out with the complaints and the medical devices.
- Clinical Audit Sample Check starts on the clock; Patient and Staff Guide Q&A has no arrival.
