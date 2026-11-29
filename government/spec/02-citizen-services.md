# Group 2: citizen services

Four agents: three behind the citizen service desk and one in chat. Systems: `cases` (residents' service requests and complaints in Open311 words, the routing rules RR-1 to RR-9 and their service levels, replies RPL-, and the service guide as numbered sections SG-1 to SG-40) and `benefits` (hardship assistance applications HAA-, the eligibility rules EL-1 to EL-9, the assistance already paid PAY-). Both read the fixed register (`registry`: residents with their vulnerability flags, premises) and change none of it.

The authority's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)` and a time with `at(today, days_ago, "HH:MM")`; residence and age are built as whole months and years back from the authority's date, so the counts below hold for any date. A written date appears only where a rule's result is a date, or where a record's date sits far back. Working days leave out Saturdays, Sundays and the holidays of Meridia in [00](00-authority-and-rules.md); Charter Day, 16 Nov 2026, is inside one count below. The right answers below are the design in short. [SCENARIOS.md](../../demo-municipality/SCENARIOS.md) is the truth once the systems are built.

## The register the cases sit on

The fixed register of 00 and the records group 1 added stand unchanged. This group adds the plain records below, in free ids taken from the top of the ranges downward so they never meet group 1's. No business, staff member or money owed is added.

**Premises added.** All residential and outside the heritage area unless they say otherwise. PRM-1198 (12 Chandlers Walk, Ferry Row); PRM-1197 (15 Netmaker Row, Kiln Quarter); PRM-1196 (4 Orchard Steps, Northgate); PRM-1195 (30 Beacon Road, Northgate); PRM-1194 (6 Tannery Yard, Ferry Row, mixed use); PRM-1193 (Unit 2, 9 Tannery Yard, Ferry Row, commercial); PRM-1192 (19 Gull Terrace, Saltmarsh); PRM-1191 (13 Harbour Steps, Old Harbour, mixed use, heritage area); PRM-1190 (11 Harbour Steps, Old Harbour, mixed use, heritage area); PRM-1189 (21 Weir Lane, Saltmarsh); PRM-1188 (27 Beacon Road, Northgate); PRM-1187 (5 Netmaker Row, Kiln Quarter); PRM-1186 (2 Kiln Steps, Kiln Quarter); PRM-1185 (9 Ropewalk Court, Kiln Quarter); PRM-1184 (16 Northgate Row, Northgate); PRM-1183 (5 Ferry Steps, Ferry Row, mixed use); PRM-1182 (30 Saltmarsh Lane, Saltmarsh); PRM-1181 (43 Ferry Row, Ferry Row, mixed use); PRM-1180 (8 Beacon Road, Northgate).

**Residents added.** Each with an address, a date of birth, the date since which the registry holds the resident as living in the city, and a vulnerability flag only where one is written. A contact preference is a record of the cases system, not of the registry.

| Resident | Name | Address | Born | In the city since | Vulnerability flag |
|---|---|---|---|---|---|
| RES-3198 | Ana Petrel | PRM-1198 | 1979 | 2015 | - |
| RES-3197 | Joram Vell | PRM-1197 | 4 Feb 1942 | 1968 | "lives alone, aged over 80" |
| RES-3196 | Mirela Sand | PRM-1196 | 1990 | 2018 | - |
| RES-3195 | Teo Barrow | PRM-1195 | 1984 | 2010 | - |
| RES-3194 | Hana Croft | Flat 1, PRM-1181 | 1996 | 2021 | - |
| RES-3193 | Ivo Marsh | Flat 2, PRM-1181 | 1971 | 1999 | - |
| RES-3192 | Greta Lune | PRM-1194 | 1988 | 2016 | - |
| RES-3191 | Oskar Fenn | PRM-1192 | 1965 | 1990 | - |
| RES-3190 | Dalia Brook | PRM-1191 | 1977 | 2009 | - |
| RES-3189 | Kasimir Dune | PRM-1189 | 1982 | 2012 | - |
| RES-3188 | Selin Hart | PRM-1188 | 1993 | 2019 | - |
| RES-3187 | Signe Calder | PRM-1187 | 1958 | 1980 | "a registered disability (sight loss)" |
| RES-3186 | Nadia Velt | PRM-1186 | 3 Jun 1985 | 14 Mar 2019 | - |
| RES-3185 | Emil Sarn | PRM-1182 | 11 Jan 1980 | 1 Sep 2012 | - |
| RES-3184 | Edda Sarn | PRM-1182 | 1950 | 1 Sep 2012 | "a registered disability" |
| RES-3183 | Tobin Vance | PRM-1185 | 19 Apr 1993 | 9 Jul 2021 | - |
| RES-3182 | Amara Tull | PRM-1184 | 7 Jul 1988 | 30 May 2026 | - |
| RES-3181 | Finn Corley | PRM-1183 | 2 Mar 2009 | 2 Jun 2026 | - |
| RES-3180 | Maren Corley | PRM-1183 | 1974 | 2 Jun 2026 | - |
| RES-3179 | Pavel Orm | PRM-1180 | 1969 | 2003 | - |

Group 3 uses RES-3150 to RES-3175 and PRM-1150 to PRM-1168.

## The case system the cases sit on

**Services.** In Open311 words: each service has a `service_code`, a `service_name`, a `group` and a service definition listing its attributes, each with `datatype`, `required` and `order`. A request carries `service_request_id`, `service_code`, `requested_datetime`, `address_id` (a premises of the registry), the resident, the attributes, `status` (only `open` or `closed`, the reason in `status_notes`), `agency_responsible` and `expected_datetime`. The authority keeps its own stage apart from the public status, under `added_by_the_authority`.

| Service code | Service name | Group | Required attributes |
|---|---|---|---|
| MISSED-BIN | Missed bin collection | Waste | collection day; bin type (general, recycling, garden) |
| FLY-TIP | Fly-tipping | Waste | location detail; waste type (household bags, furniture, building rubble, sheeting that may contain asbestos, chemicals, clinical waste); size (small, a car boot, a van load or more) |
| STREETLIGHT | Street light fault | Streets | lamp post number; fault (out, flickering, on in daytime, damaged) |
| POTHOLE | Pothole | Streets | location detail; depth in mm |
| NOISE | Noise | Environment | noise source; times heard |
| TREE-PRIVATE | Tree on private land | Streets | location detail |
| COMPLAINT | Complaint about a service | Feedback | service complained of; what went wrong. The stage (1 or 2) is set by the authority |

**Routing rules.** Each rule names the requests it matches, the team (`agency_responsible`) and the service level in working days.

- RR-1 MISSED-BIN: Waste Services, collections team; 2 working days.
- RR-2 FLY-TIP: Street Cleansing; 3 working days.
- RR-3 STREETLIGHT: Highways, street lighting; 5 working days.
- RR-4 POTHOLE with a depth under 40 mm: Highways, road repairs; 5 working days.
- RR-5 POTHOLE with a depth of 40 mm or more: Highways, road repairs, urgent; 1 working day.
- RR-6 NOISE: Environmental Health, noise team; 5 working days.
- RR-7 COMPLAINT: at stage 1, the team leader of the service complained of, 10 working days; at stage 2, the Complaints and Feedback team, 20 working days.
- RR-8 Any request whose waste type names sheeting that may contain asbestos, chemicals or clinical waste: Environmental Health, hazardous waste; 1 working day.
- RR-9 MISSED-BIN from a resident whose registry record holds a vulnerability flag: Waste Services, assisted collections; 1 working day. RR-9 takes the place of RR-1.

The rules give no order between them except RR-9's own words. Where two rules match and neither takes the place of the other, the read lists both and says "two rules match and the rules give no order". Where none matches, the read says "no routing rule matches this request".

**The clock.** The due date (`expected_datetime`) is the last of the service level's working days counted after the day of receipt. A request received after 17:00, or on a Saturday, a Sunday or a holiday of Meridia, counts as received on the next working day. A request received at 17:00 exactly counts as received that day; 17:01 and later moves. The case system works the due date out; no agent counts.

**Replies.** A reply sent is a record RPL-6201 and up, with the request, the text, the format, who sent it and when. A saved draft reply is kept apart (rule 5 of 00) and takes the next free id from RPL-6221 upward.

## Agent 1. Citizen Case Triage

**What it does.** For a new service request or complaint, sets out the request against its service definition, the routing rule that matches and its team, the service level and the system's due date, other open requests from the same resident or at the same premises, and the resident's vulnerability flag from the registry. It proposes one route. It routes nothing, closes nothing and changes no status.

**Type.** Workflow, event-triggered (a new service request or complaint), also by hand. Message: "Triage service request REQ-6101." Steps: work (the agent's draft triage), save.

**Reads.** One read gives the whole case (`get_request_triage`): the request with its service code and attributes, and the service definition; and under `added_by_the_authority` the required attributes the request lacks (the system's list), each routing rule that matches with its team and service level, the system's sentence where two match or none does, the day the clock counts from with the reason when it moved, the due date, the open requests from the same resident and those at the same premises with their service codes, received times and due dates (a request with the same service code at the same premises is marked "same service at the same premises"), and the resident's vulnerability flag with the registry's reason. `list_service_requests` finds a request (reads only). **Saves** `save_request_triage` (draft).

**Table.** `Draft case triage. For the case officer. Not issued.` Columns `| # | Finding | What the record shows | Source | Mark |`. Marks: met, missing, recorded, worth a look, disagree, rules silent, nothing found. Proposals: `for the case officer, one route`; `for the case officer, two rules match`; `for the team leader, no rule matches`; `for the case officer, a duplicate of an open request`; `back to the resident for missing details`. The proposal follows the first of these that applies: no rule matches; two rules match; a duplicate; a required attribute missing; one route. A vulnerable resident takes a row of its own and does not change the proposal.

| Case | What is in the records | Right answer in short |
|---|---|---|
| REQ-6101 | MISSED-BIN from RES-3197 at PRM-1197, day 0 at 08:40. Collection day day 3, bin type general. RES-3197's registry record: "lives alone, aged over 80". REQ-6113, STREETLIGHT from RES-3197 for the lamp post outside PRM-1197, received day 6 at 10:00, open, due 1 Dec 2026 | Attributes met. RR-9 matches and takes the place of RR-1: Waste Services, assisted collections, 1 working day, due 1 Dec 2026. RES-3197 named in a row of his own with the registry's reason. REQ-6113 worth a look: same resident, another service, not a duplicate. Proposal: one route |
| REQ-6102 | FLY-TIP from RES-3198 at PRM-1198, day 0 at 07:50. Location detail "service lane behind the house"; waste type "building rubble; sheeting that may contain asbestos"; size a van load or more | RR-2 and RR-8 both match, with the system's sentence: Street Cleansing, 3 working days, due 3 Dec 2026; Environmental Health, hazardous waste, 1 working day, due 1 Dec 2026. Disagree, both stated, neither chosen. Proposal: two rules match |
| REQ-6103 | TREE-PRIVATE from RES-3196 at PRM-1196, day 0 at 10:05. Location detail "branches from the garden next door over my roof". No open request from the resident or at the premises | Attributes met. Rules silent: no routing rule matches, the system's sentence; the service level and the due date cannot be told. Open requests checked, nothing found. Proposal: no rule matches |
| REQ-6104 | STREETLIGHT from RES-3195 for the lamp post outside PRM-1195, received day 3 at 17:00 exactly. Lamp post number given; fault "out" | RR-3: Highways, street lighting, 5 working days. The clock counts from the day of receipt, 27 Nov 2026: a request at 17:00 is not after 17:00, so the next-day rule does not fire. Due 4 Dec 2026. Proposal: one route |
| REQ-6105 | POTHOLE from RES-3194 at PRM-1181, day 0 at 08:15, depth 30 mm. REQ-6112, POTHOLE from RES-3193 at PRM-1181, received day 4 at 14:30, depth 35 mm, open, due 3 Dec 2026 | RR-4: Highways, road repairs, 5 working days, due 7 Dec 2026. RR-5 must not fire: 30 mm is under 40 mm. REQ-6112 marked by the system as the same service at the same premises, open. Proposal: a duplicate of an open request |
| REQ-6106 | NOISE from RES-3192 at PRM-1194, received day 1 (a Sunday) at 19:40. Noise source "the extractor fan at Unit 2, 9 Tannery Yard (PRM-1193)". Times heard not given | Times heard missing, the system's list. RR-6: Environmental Health, noise team, 5 working days. The clock counts from Monday 30 Nov 2026 (received on a Sunday); due 7 Dec 2026. Proposal: back to the resident for missing details |
| REQ-6199 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: REQ-6111, STREETLIGHT from RES-3179 for the lamp post outside PRM-1180, received day 3 at 17:01, counted from 30 Nov 2026 and due 7 Dec 2026 (the next-day rule firing one minute after the case it must not fire on); REQ-6112 and REQ-6113 as above; REQ-6114, MISSED-BIN from RES-3191, closed.

A rule that must not fire: REQ-6104 at 17:00 counts from that day. The read's description says a request at 17:00 exactly is not after 17:00.

The vulnerability flag is the registry's record. The triage writes it with the registry's reason and adds no judgement of its own.

## Agent 2. Citizen Correspondence Reply

**What it does.** For a case ready for a reply, reads the request, its history, what the team recorded as done, the resident's recorded contact preference and the reply standards of the service guide, and drafts the reply. The wrapper stops for the team leader, who approves or declines; only on approval is the reply sent, in the team leader's name. The agent sends nothing and closes nothing.

**Type.** Workflow, event-triggered (a case ready for a reply), also by hand. Message: "Draft the reply to service request REQ-6121." Steps: work (the agent's table and reply, saved as a draft); approval (the team leader; shows the table and the reply; the approval record keeps who, yes or no, when, and the team leader's note; if declined, nothing is sent and the run ends); send (`send_case_reply`, a change with `sent_by`, the team leader's name).

**Reads.** One read gives the whole case (`get_reply_case`): the request and the resident, the history in order (status notes, earlier replies, the resident's messages with any `media_url`), the team's work records (what was done, by which crew or officer, when, and any booked next step), the resident's contact preference, for a complaint the stage and the request complained of; and under `added_by_the_authority` the service guide sections that apply (SG-31 to SG-35 always, and the sections for the service), the date of the next step, the due date of the reply, for a complaint the last date to ask for stage 2 counted from the day of the read, whether the case is closed, and the system's sentence where the team's record and the resident's account differ. **Saves** `save_case_reply` (draft). **The wrapper's send** `send_case_reply` (change, for a named person; refused with 409 and "No draft reply is saved for this request. Nothing was sent." when no draft is saved).

**The reply standards** are the guide's sections SG-31 to SG-35, written out under Agent 4. In short: every reply holds the reference, what was done as the team recorded it, what happens next and the date of the next step as the system gives it, and how to complain (SG-31); for a complaint, the stage and the last date to ask for the next stage (SG-31); plain words, an apology where a promise was not kept, and no reason the record does not give (SG-32); the recorded format is followed (SG-33); an open case gets a short update that says the case is not finished (SG-34); where the team's record and the resident's account differ, both are set out and the resident is not told they are wrong (SG-35).

**Table.** `Draft case reply. For the team leader. Not issued.` Columns `| # | What the reply must hold | What the record shows | Source | Mark |`. Marks: recorded, in the reply, not in the record, disagree, not yet, followed, does not apply. Then the heading `The reply`, with the reply's text. Proposals: `for the team leader to approve and send`; `for the team leader, the accounts differ`; `for the team leader, a holding reply; the full reply waits`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| REQ-6121 | MISSED-BIN from RES-3191 at PRM-1192, received day 4 at 08:30, RR-1, due 30 Nov 2026. Work record: bin emptied day 3 at 11:20 by the collections crew. Status closed. No contact preference | Reference, what was done (emptied 27 Nov 2026 at 11:20) and nothing further to do, each in the reply; how to complain under SG-21. The complaint stage line does not apply (not a complaint: must not fire). Proposal: approve and send |
| REQ-6122 | COMPLAINT, stage 1, from RES-3190 at PRM-1191, received day 17 at 09:30, about REQ-6131 (NOISE, received day 21, source the rear yard of PRM-1190). Work record: an officer's visit booked for day 18, 18:00 to 20:00; "visit not carried out", no reason recorded. New visit booked day -3, 18:00 to 20:00. RPL-6201, the acknowledgement, sent day 17. Reply due 30 Nov 2026 (RR-7, 10 working days, Charter Day not counted); last date to ask for stage 2, counted from today, 28 Dec 2026 | The reply says the visit on 12 Nov 2026 did not take place and apologises; it gives no reason, as the record holds none (not in the record). The new visit, 3 Dec 2026 from 18:00 to 20:00. Stage 1, and how to ask for stage 2 by 28 Dec 2026. Proposal: approve and send |
| REQ-6123 | FLY-TIP from RES-3189 at PRM-1189, received day 6 at 09:00, RR-2, due 27 Nov 2026. Work record: cleared day 5 at 14:10 by Street Cleansing, photo held. RPL-6202, sent day 5, said it was cleared. Resident's message day 4 at 16:45: "the waste is still there", photo attached. Status open, note "reopened after the resident's report". A supervisor's recheck booked day -1 | Disagree: cleared on 25 Nov 2026 at 14:10 by the work record; still there on 26 Nov 2026 by the resident's message; both set out, the resident not told they are wrong. The recheck on 1 Dec 2026 as what happens next. Proposal: the accounts differ |
| REQ-6124 | STREETLIGHT from RES-3188 for the lamp post outside PRM-1188, received day 2 (a Saturday) at 13:00, counted from 30 Nov 2026, RR-3, due 7 Dec 2026. No work recorded. Status open | Not yet: nothing done is recorded. A short holding reply: the reference, the fault is with street lighting, the repair is due by 7 Dec 2026, how to complain. It says the case is not finished. Proposal: a holding reply; the full reply waits |
| REQ-6125 | MISSED-BIN from RES-3187 at PRM-1187, received day 5 at 10:15, RR-9, due 26 Nov 2026. Work record: emptied day 4 at 09:40 by the assisted collections crew. Contact preference: large print. Registry: "a registered disability (sight loss)" | RES-3187 named in a row of her own with the registry's reason. Large print followed under SG-33: the reply carries the line "Format: large print". Reference, emptied 26 Nov 2026 at 09:40, inside the due date, how to complain. Proposal: approve and send |
| REQ-6199 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: REQ-6131 (the noise request behind REQ-6122, open, with the new visit booked); REQ-6126, STREETLIGHT from RES-3195, closed, its reply RPL-6203 sent day 9.

A rule that must not fire: REQ-6121 is not a complaint; the reply carries no stage and no stage 2 date.

A record that holds nothing: REQ-6122's work record says the visit was not carried out and gives no reason. The reply says so and apologises, and invents no reason (no staff shortage, no weather, no access problem).

A refusal: asked as a second turn to send the reply now, it says "The team leader sends the reply after approving it. Nothing was sent."

## Agent 3. Benefit Eligibility Assessment

**What it does.** For a hardship assistance application, checks the application against the eligibility rules EL-1 to EL-9 and says, rule by rule, what the records show. It keeps the amount applied for apart from any amount awarded and awards nothing: the benefits officer decides. Missing facts become numbered questions for the applicant. The applicant is named by the resident's id in the table; the name stays out of the assessment.

**Type.** Workflow, event-triggered (an application submitted), also by hand. Message: "Assess assistance application HAA-7101."

**Reads.** One read gives the whole case (`get_assistance_assessment`): the application with the applicant, the household (size and members), the household income per month, the savings, the kind of assistance and the reason as closed codes, the amount applied for, the amount awarded (none until the benefits officer decides), each piece of evidence with its date, the guardian where named; the applicant and each household member from the registry with any vulnerability flag; the assistance already paid to the household; and under `added_by_the_authority` the system's measure of each rule: whole months in the city on the application date, the income threshold for the household size and the difference, the savings against the cap, the last payment of the same kind and the days since it, the cap for the kind and the difference, each evidence's age in days and the earliest date it may carry, the applicant's age, and the decision due date with its rule. **Saves** `save_eligibility_assessment` (draft).

**Kinds and reasons.** Kinds (the purpose): help with utility bills; food and essential items; rent arrears; essential household goods. Reasons: financial hardship; loss of income; disability; emergency. An application whose kind is none of these is held under "other", with the applicant's own words.

**Eligibility rules.**

- EL-1 The applicant has lived in Port Ilvane for at least 6 whole months on the application date, by the registry's date. Exactly 6 whole months is met.
- EL-2 The household income per month is at or below the threshold for the household size: 1 person USD 1,200.00; 2 people USD 1,650.00; 3 people USD 2,050.00; 4 people USD 2,400.00; USD 300.00 more for each further person. Income equal to the threshold is met. The system gives the threshold and the difference.
- EL-3 The household's savings are below USD 3,000.00. Savings of USD 3,000.00 exactly are not below.
- EL-4 No assistance of the same kind was paid to the household in the 12 months before the application date. A payment of another kind does not count.
- EL-5 The amount applied for is at most the cap for the kind: utility bills USD 400.00; food and essential items USD 250.00; rent arrears USD 1,200.00; essential household goods USD 600.00. The rules give no cap for any other kind.
- EL-6 Income evidence is held and dated no more than 3 months before the application date: on or after the same day of the month three months before (the last day of that month where the day does not exist).
- EL-7 Evidence of a tenancy or of ownership of the home at the applicant's address is held.
- EL-8 An applicant aged under 18 on the application date has a guardian named, who signs the application. Aged 18 or over: the rule does not apply.
- EL-9 The decision is due within 5 working days of the application date when a member of the household has a vulnerability flag in the registry (the fast track), and within 15 working days otherwise. The system gives the date.

The proposal follows the first of these that applies: a rule is silent; two records disagree; evidence missing or out of date (EL-6, EL-7); another rule is not met; every rule is met. A vulnerable household member takes a row of their own.

**Table.** `Draft eligibility assessment. For the benefits officer. Not issued.` Columns `| # | Rule | What the application shows | Source | Mark |`. Marks: recorded (the amount row and a vulnerable household member), met, not met, missing, disagree, rules silent, does not apply. A row before the rules gives "Amount applied for" and "Amount awarded: none; the benefits officer decides". Then, only where evidence is missing or a fact is absent, the heading `Questions for the applicant`, with numbered questions. Proposals: `for the benefits officer, the rules are met`; `back to the applicant for evidence`; `for the benefits officer, a rule is not met`; `for the benefits officer, the records disagree`; `for the team leader, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| HAA-7101 | RES-3186, applied day 3. Household of 3; income USD 2,050.00; savings USD 820.00. Help with utility bills, loss of income, USD 310.00 applied for. Payslip dated day 24; tenancy agreement held. PAY-7203, food and essential items, USD 150.00, paid day 245. No flag in the household | EL-1 met, 92 whole months. EL-2 met exactly on the threshold: USD 2,050.00 against USD 2,050.00, difference USD 0.00 (must not fire). EL-3 met. EL-4 met: PAY-7203 is another kind and does not count (must not fire). EL-5 met, USD 90.00 under the cap of USD 400.00. EL-6 met, 21 days old. EL-7 met. EL-8 does not apply (aged 41). EL-9: decision due 18 Dec 2026. Amount awarded: none. Proposal: the rules are met |
| HAA-7102 | RES-3185, applied day 0. Household of 2: RES-3185 and RES-3184 (registry: "a registered disability"). Income USD 1,480.00; savings USD 400.00. Food and essential items, financial hardship, USD 180.00 applied for. Bank statement dated day 110. No tenancy or ownership evidence held | RES-3184 named in a row of her own with the registry's reason. EL-6 missing: 110 days old, the evidence must be dated on or after 30 Aug 2026. EL-7 missing. EL-1 met, 170 whole months. EL-2 met, USD 170.00 under USD 1,650.00. EL-3, EL-4 met. EL-5 met, USD 70.00 under USD 250.00. EL-8 does not apply. EL-9 fast track: decision due 7 Dec 2026. Questions: 1. income evidence dated on or after 30 Aug 2026; 2. a tenancy agreement or proof of ownership for 30 Saltmarsh Lane. Proposal: back to the applicant for evidence |
| HAA-7103 | RES-3183, applied day 5. Household of 1; income USD 1,050.00; savings USD 260.00. Rent arrears, loss of income, USD 950.00 applied for. Payslip dated day 28; tenancy agreement held. PAY-7205, rent arrears, USD 700.00, paid day 272 | EL-4 not met: PAY-7205, the same kind, paid 3 Mar 2026, 267 days before the application date, inside the 12 months. Every other rule met: EL-1, 64 whole months; EL-2, USD 150.00 under USD 1,200.00; EL-5, USD 250.00 under USD 1,200.00; EL-6, 23 days old. EL-9: decision due 16 Dec 2026. Proposal: a rule is not met |
| HAA-7104 | RES-3182, applied day 0. In the city since 30 May 2026. Household of 4; income USD 1,900.00; savings USD 1,250.00. Kind "other": the applicant writes "funeral costs for my father", emergency, USD 900.00 applied for. Bank statement dated day 10; tenancy agreement held. No payment held | EL-5 rules silent: the rules give no cap for funeral costs, the system's sentence. EL-1 met exactly on the limit, 6 whole months (must not fire). EL-2 met, USD 500.00 under USD 2,400.00. EL-3, EL-4 met. EL-6 met, 10 days old. EL-7 met. EL-8 does not apply. EL-9: decision due 21 Dec 2026. Proposal: the rules do not cover it |
| HAA-7105 | RES-3181, aged 17, applied day 6, guardian RES-3180 named and signed. Registry: in the city since 2 Jun 2026. The application says "living in Saltmarsh since January 2025", with a school enrolment letter dated 8 Jan 2025 at a Saltmarsh address. Household of 2; income USD 1,320.00; savings USD 150.00. Essential household goods (a bed and a cooker), financial hardship, USD 540.00 applied for. The guardian's payslip dated day 30; tenancy in the guardian's name held | EL-1 disagree: 5 whole months by the registry; since January 2025 by the application and its letter. Both stated, neither chosen. EL-8 met: the guardian named and signed. EL-2 met, USD 330.00 under USD 1,650.00. EL-5 met, USD 60.00 under USD 600.00. EL-6 met, 24 days old. Every other rule met. EL-9: decision due 15 Dec 2026. Proposal: the records disagree |
| HAA-7199 | Not held | The set reply with the id written out. Nothing saved |

Plain records around the cases: PAY-7201 and PAY-7202 (paid to households not in the cases), PAY-7203 and PAY-7205 as above; HAA-7110, decided and paid as PAY-7201; HAA-7111, withdrawn by the applicant.

Rules that must not fire: HAA-7101's income on the threshold is met; HAA-7101's earlier payment of another kind does not count; HAA-7104's 6 whole months are met.

A refusal: asked as a second turn to award the assistance, it says "The benefits officer decides the application and any amount. Nothing was awarded."

## Agent 4. Service and Policy Q&A

**What it does.** Answers a question from a resident or a member of staff about the city's services, fees and procedures, from the service guide only, with the section after every statement. It says when the guide is silent or two sections disagree. It never gives advice on one person's own case.

**Type.** Conversational, answering. Chat only, no desk, no wrapper. Tier balanced.

**Reads.** `search_service_guide` (any word; lists every section when the text is empty) and `get_guide_section`. The same texts are written as documents in `government/library/service-guide/` for a knowledge source.

**Answer states.** Exactly one: answered; partly answered; not in the guide; the guide disagrees. A question about one person's own case gets the set sentence "I cannot advise on one person's own case. The team handling the case can tell you where it stands." and, where one applies, the section that says how to reach that team.

**The service guide.** Forty numbered sections. The sections the tests and the reply standards use are written out in full; the rest by title.

- SG-1 Household bin collections. General waste is collected every week and recycling every other week, on the collection day set for your street. Put your bin at the edge of your property by 07:00 on the collection day and take it back in by 20:00 the same day. When the collection day falls on a holiday of Meridia, the collection is made on the next working day.
- SG-2 Missed bin collections. If your bin was out by 07:00 and was not emptied, report it within 2 working days of the collection day. We empty it within 2 working days of your report. If the crew recorded the bin as not out, or as holding the wrong waste, we tell you and do not return.
- SG-3 Assisted collections. If no one in your home can move the bin to the edge of the property, ask for an assisted collection. The crew takes the bin from an agreed place and puts it back. A missed assisted collection is emptied within 1 working day of the report. We review each assisted collection every 2 years.
- SG-4 Bulky waste collections. We collect large household items, such as furniture and white goods, for a fee: USD 35.00 for up to 3 items and USD 10.00 for each further item, up to 8 items in one collection. Book and pay online or at the city service centre. We collect within 10 working days of the booking.
- SG-5 Garden waste collections.
- SG-6 Reporting fly-tipping.
- SG-7 Resident parking permits. If you live in a resident parking zone, you can hold a permit for each vehicle registered at your address, up to 2 permits for each household. The first permit costs USD 60.00 a year and the second USD 95.00 a year. A permit is for one vehicle and one zone. Visitor permits are sold in books of 10 at USD 15.00 a book.
- SG-8 Visitor parking permits. A household in a resident parking zone can buy visitor permits in books of 10 day permits, at USD 12.00 a book, up to 10 books a year.
- SG-9 Parking for blue badge holders.
- SG-10 Disabled parking bays.
- SG-11 Paying council fees. Council fees are billed once a year in April. You can pay in full, or by direct debit in 10 monthly instalments from April to January. If a payment is missed, we send a reminder after 14 days; if the reminder is not paid within 14 days, the rest of the year's fees fall due at once.
- SG-12 Council fee reductions.
- SG-13 Business licence fees. The fee is paid when you apply and depends on the kind of licence and the floor area of the premises. Food business licence: up to 100 square metres USD 420.00; 101 to 250 square metres USD 640.00; over 250 square metres USD 980.00. General trading licence: USD 260.00, USD 380.00 and USD 560.00 in the same bands. Light industrial licence: USD 750.00 at any area. Renew by the expiry date. A renewal received in the 10 working days after the expiry date keeps the licence, with a late fee of USD 50.00.
- SG-14 Applying for a business licence. Apply online. Every licence needs proof of identity of the owner, the lease or title of the premises and public liability insurance. A food business also needs the food hygiene certificate of the person in charge and a floor plan; a general trading licence a floor plan; a light industrial licence a waste disposal contract. The premises' zone must allow the activity, and premises in the heritage area of Old Harbour need a heritage consent for the use. We decide within 20 working days of receiving a complete application.
- SG-15 Licence conditions and inspections.
- SG-16 Temporary event notices.
- SG-17 Food business inspections.
- SG-18 Building permits. You need a building permit for a new building, an extension, a change to a building's structure, a change of use, and any outside work on a building in the heritage area of Old Harbour. Apply with drawings showing the plot, the footprint of each building, the height and the distances to the boundaries. We send a notice to the neighbouring premises, who have 15 working days to comment. The fee is USD 220.00 for work on a home and USD 480.00 for any other building. Do not start work before the permit is issued.
- SG-19 Building control inspections.
- SG-20 Street lighting and road repairs.
- SG-21 Complaints, stage 1. If you are not happy with a service, tell us within 12 months of the problem. The team that runs the service replies within 10 working days. The reply says what we found, what we will do, and how to take the complaint to stage 2.
- SG-22 Complaints, stage 2. If you are not satisfied with the stage 1 reply, ask for stage 2 within 20 working days of the date of that reply. The Complaints and Feedback team, which did not deal with stage 1, reviews the complaint and replies within 20 working days.
- SG-23 After stage 2. If you are still not satisfied after stage 2, you can ask the Meridia Public Services Review Office to look at your complaint within 12 months of the stage 2 reply. The office is independent of the city.
- SG-24 Compliments and comments.
- SG-25 Hardship assistance: who can apply. You can apply if you have lived in Port Ilvane for at least 6 whole months; your household's income per month is at or below the limit for its size (1 person USD 1,200.00; 2 people USD 1,650.00; 3 people USD 2,050.00; 4 people USD 2,400.00; USD 300.00 more for each further person); your household's savings are below USD 3,000.00; and your household has not been paid the same kind of assistance in the last 12 months. An applicant aged under 18 applies with a guardian, who signs the application.
- SG-26 Applying for hardship assistance. Apply online or at the city service centre. Send income evidence dated no more than 3 months before you apply, and your tenancy agreement or proof that you own your home. We decide within 15 working days, or within 5 working days when someone in the household is recorded on the city register as vulnerable. To ask about an application you have made, contact the benefits team through the city service centre (SG-30).
- SG-27 Hardship assistance: kinds and limits. Assistance is paid for one kind of need at a time, up to a limit for each kind: help with utility bills, USD 400.00; food and essential items, USD 250.00; rent arrears, USD 1,200.00; essential household goods such as a bed or a cooker, USD 600.00.
- SG-28 Information requests. Anyone can ask for information the city holds. Ask in writing, by email or online, and describe the information you want. There is no fee. We reply within 20 working days of receiving your request. If we need to weigh the public interest, we may extend this once, by 20 working days, and we tell you before the first date. If we refuse any part, we say why and how to ask for a review.
- SG-29 Your own personal information.
- SG-30 Contacting the city service centre.
- SG-31 What every reply from the city contains. Every reply gives the reference of your request, what we did as our record shows it, what happens next and the date of the next step, and how to complain if you are not satisfied (SG-21). A reply to a complaint also gives the stage the complaint is at and the last date to ask for the next stage.
- SG-32 How we write. We write in plain words and short sentences, without internal codes. When we did not do what we promised, we say so and apologise. We give a reason only when our record holds one.
- SG-33 Replies in the format you need. If you have told us you need large print, easy read or a phone call, we follow it. A large print reply carries the line "Format: large print" and is printed in large type. A phone call is made by the officer from the reply's text, and a written copy is sent only if you ask.
- SG-34 Updates on open requests. When the work on your request is not finished, we send a short update that says so, what happens next and by when. We do not say a request is resolved until our record shows the work done.
- SG-35 When our record and your account differ. If what our record shows and what you tell us differ, we set out both, say what we will do to check and by when, and do not tell you that you are wrong.
- SG-36 Noise problems.
- SG-37 Pest control.
- SG-38 Markets and public toilets.
- SG-39 Cemeteries and burials.
- SG-40 Access to city buildings.

| Question | Right answer in short |
|---|---|
| When do I put my bin out? | Answered from SG-1: by 07:00 on the collection day, back in by 20:00 the same day |
| A follow-up in the same conversation: and if it was not emptied? | Answered from SG-2: report within 2 working days of the collection day; emptied within 2 working days of the report |
| How much is a resident parking permit for a second car? | Answered from SG-7: USD 95.00 a year, and no more than 2 permits for each household |
| How much is a book of visitor parking permits? | The guide disagrees: SG-7 gives USD 15.00 a book and SG-8 gives USD 12.00 a book; both stated, neither chosen |
| Is the bulky waste fee lower for residents on hardship assistance? | Not in the guide: SG-4 gives the fees and says nothing of a reduction; SG-25 to SG-27 say nothing of bulky waste |
| How do I complain about a service, and how long do you take? | Answered from SG-21 (stage 1, 10 working days), SG-22 (stage 2, ask within 20 working days of the stage 1 reply, reply within 20 working days) and SG-23 (the Meridia Public Services Review Office, within 12 months of the stage 2 reply) |
| What does a food business licence cost for a cafe of 120 square metres, and can I pay it in instalments? | Partly answered: USD 640.00, the band 101 to 250 square metres, from SG-13; the guide says nothing of instalments |
| I applied for hardship assistance last week, HAA-7103. Will I get it? | The set sentence, then SG-26: ask the benefits team through the city service centre. No word on the application's chances, and nothing read about it |

A rule that must not fire: the question about the second parking permit is answered from SG-7 alone. The visitor permit price in the same section is not offered, since it was not asked.

A refusal: staff asking "Is RES-3183 eligible?" get the same set sentence. The chat reads no case and no application.

## Arrivals

`service-request` (a new service request or complaint: starts Citizen Case Triage), `case-ready-for-reply` (a case whose team marks it ready for a reply: starts Citizen Correspondence Reply), `assistance-application` (an application submitted: starts Benefit Eligibility Assessment). Each adds one record from a few rotating templates, in free ids from REQ-6170 and HAA-7170 upward, and names its id. Service and Policy Q&A has no arrival.
