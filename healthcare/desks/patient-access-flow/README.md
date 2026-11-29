# Patient access and flow desk

The settings folder that turns the Katonic case desk into the patient access and flow desk of a hospital and clinic network. Four kinds of case sit in one queue: the triage of a referral received, the weekly validation of a service's waiting list, the discharge readiness review of an admission whose expected date of discharge is near, and the morning capacity huddle. Each kind goes to its own agent. A coordinator or manager decides.

Halverne Health (an invented organisation), its patients, practitioners, referrals, waiting lists, admissions and wards are invented. Nothing on this desk is clinical advice.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Referral | [Referral Triage](../../agents/referral-triage/README.md) | The referral as received | Sets the referral against the referral criteria RC-1 to RC-9: service, cover, referrer, required items, urgency as each record states it, two week booking, age, other open referrals, and the register's flag in a row of its own | The referral coordinator; the clinician grades |
| Waiting list | [Waiting List Validation](../../agents/waiting-list-validation/README.md) | A service, or one entry | For each open entry: clock start, weeks waited, weeks to breach, what the records show, and the one action the rules WL-1 to WL-8 give | The waiting list coordinator; the clinician decides any restart |
| Discharge readiness | [Discharge Readiness Review](../../agents/discharge-readiness-review/README.md) | The admission | Sets the admission against the discharge criteria DC-1 to DC-9, names a delay only with the record behind it, and the flag in a row of its own | The ward manager; the consultant decides discharge |
| Capacity huddle | [Capacity Huddle Summary](../../agents/capacity-huddle-summary/README.md) | The day | For each ward: beds and occupancy, the day's discharges and admissions, the delayed patients, and the level under EL-1 to EL-6 | The site manager |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in the agent's own words and repeats the Output section of the agent's `instructions.md`. The case ends with the message the agent's own tests send, for example "Triage referral REF-6101.", "Validate the waiting list for the orthopaedics service.", "Review discharge readiness for admission ENC-7101." or "Prepare the capacity huddle summary for 30 Nov 2026." The agent reads the record itself from the organisation's access or inpatient system.

## What the desk does not do

A decision on this desk records that a clinician, coordinator or manager accepts, sends back or sets aside the agent's draft, and nothing more. It accepts, grades or rejects no referral, sets no urgency, books no appointment, transport, care package or follow-up, restarts or pauses no clock, takes no one off a list, sends no letter or request, discharges no one, moves no patient, opens or closes no bed and sets no escalation level. The desk calls no change operation of the organisation (`send_patient_letter` included). "Put to the clinician to grade" records that the clinician grades the referral and accepts or returns it; "Book within the two week pathway" records that the referral coordinator books it in the access system; "Accept the actions" records that the waiting list coordinator books, writes or validates; "Ready for the consultant" records that the consultant decides the discharge; "Accept the summary for the huddle" records that the site manager decides at the huddle. Nothing here is clinical advice. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top. Each line has the title (the id or the service or the day, and a few words), when (received, read, expected, snapshot time, or entered by hand) and the status.
- **A chip of its own**, "Safeguarding flag" or "Vulnerability flag", in blue like its mark, in the queue and in the head of a case where a patient named in it has the register's flag. The head names the patient and the register's reason. In the demo: REF-6104 (PAT-1105), ENC-7102 and the huddles of 28, 29 and 30 Nov 2026 (PAT-1122), safeguarding; the orthopaedics list and WLE-6305 (PAT-1114), vulnerability. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. A row's lines carry the labels of its kind: "The referral shows", "Source"; "Clock start", "Weeks waited", "Weeks to breach"; "The records show", "Source"; "Beds and occupancy", "Today", "Delayed, medically optimised".
- **No card for long writing.** None of the four agents writes a letter.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Referral, discharge | met | Quiet: grey, a tick |
| Referral, discharge | not met | Red, a cross: the criterion is not kept |
| Referral | does not apply | Quiet: grey, a dash |
| Discharge | not needed | Quiet: grey, a dash |
| Referral, discharge, huddle | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |
| Discharge | delay on record | Amber, an exclamation mark |
| Every kind | flag on record | Blue, a dot: a record of the register, not a judgement |
| Waiting list | records disagree | The brand colour, a not-equal sign |
| Waiting list | restart to decide, validation letter, book before breach | Amber, an exclamation mark |
| Waiting list | breached | Red, an exclamation mark: an action for the service manager, not a failed check, so no cross |
| Waiting list | paused | Neutral, a dot |
| Waiting list | no action | Quiet: grey, a dot |
| Huddle | level 1 | Quiet: grey, a dot |
| Huddle | level 2 | Neutral, a dot |
| Huddle | level 3 | Amber, an exclamation mark |
| Huddle | level 4 | Red, an exclamation mark |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Referral | Put to the clinician to grade | The triage is accepted; the clinician grades the referral and accepts or returns it |
| Referral | Book within the two week pathway | The referral coordinator books the first appointment by the last day to book |
| Referral | Back to the referrer | What the referrer must send or settle. The case waits; the answer is added and the agent drafts again |
| Waiting list | Accept the actions | The coordinator books, writes or validates; the clinician decides any restart |
| Waiting list, huddle | Settle a record first | The record to settle and who settles it. The case waits |
| Discharge readiness | Ready for the consultant | The review goes to the consultant responsible, who decides the discharge |
| Discharge readiness | Criteria still open | What is open and who settles it. The case waits |
| Capacity huddle | Accept the summary for the huddle | The site manager decides on beds, moves and escalation at the huddle |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a referral, "the records disagree" and "a criterion not met" mark "Back to the referrer", as the referrer is asked which urgency is meant or about the other open referral, and "the rules do not cover it" marks "Put to the clinician to grade", as the clinician grades a referral the criteria do not name; on a discharge review, "the records disagree" marks "Criteria still open" and "the rules do not cover it" marks "Ready for the consultant", who decides the discharge. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-three demo cases

In the order of the queue. Every figure is what the invented organisation returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| REF-6102 | RC-6 not met: last day to book 30 Nov 2026, 0 days left. A two week booking is due |
| REF-6105 | RC-5 disagree: urgent by the form, routine by the letter; RC-2 met, the cover ends on the received date. The records disagree |
| REF-6106 | RC-3 rules silent: the referrer is a consultant of the organisation. The rules do not cover it |
| REF-6104 | RC-8 not met (REF-6112 open); RC-7 met, 16 on his birthday; RC-9 flag on record, PAT-1105. A criterion not met |
| REF-6103 | RC-4 not met: current medicines and a resting ECG report missing. Back to the referrer for information |
| REF-6101 | Every criterion met; REF-6110 closed and does not count. For the clinician to grade |
| REF-6199 | Not held: two sentences |
| Orthopaedics | Nine entries: WLE-6301 no action; WLE-6302 book before breach (breach date today, not breached); WLE-6303 breached (-2), the hospital cancellation does not restart; WLE-6304 paused; WLE-6305 restart to decide, then PAT-1114's flag row; WLE-6306 validation letter (84 days); WLE-6307 no action (83 days); WLE-6308 records disagree; WLE-6309 rules silent. A record to settle first |
| Cardiology | WLE-6320 to WLE-6322, no action. Every entry has an action |
| WLE-6305 | Its row and the flag row. Every entry has an action |
| Neurosurgery | The service table holds no such service: two sentences |
| WLE-6399 | Not held: two sentences |
| ENC-7102 | DC-3, DC-4, DC-6 not met; delay on record (the care home's assessment on 2 Dec 2026); PAT-1122's flag row. Criteria still open |
| ENC-7104 | DC-1 (entry not by the consultant responsible), DC-5, DC-9 not met; the date passed 2 days ago and no reason is named. Criteria still open |
| ENC-7103 | DC-2 disagree: the pharmacy record and the nursing note. The records disagree |
| ENC-7105 | DC-4 rules silent: a step-down flat of the housing team. The rules do not cover it |
| ENC-7101 | Every criterion met; DC-4 starts on the expected date. For the consultant |
| ENC-7199 | Not held: two sentences |
| 30 Nov 2026 | Kestrel level 2; Heron level 3 at 95.8%, 0 free is not below zero; PAT-1122's flag row; Osprey level 1; Plover level 2 exactly on 85.0%; Tern rules silent; Curlew disagree. A record to settle first |
| 29 Nov 2026 | Kestrel level 4, 2 beds short; Heron level 2 at 91.7%; flag row. A ward at level 3 or 4 |
| 28 Nov 2026 | Kestrel level 3 exactly on 92.0%; flag row. A ward at level 3 or 4 |
| 27 Nov 2026 | Kestrel level 2, Heron level 1 at 83.3%; no flag row. No ward above level 2 |
| 1 Dec 2026 | No snapshot held (CAP-2026-12-01): two sentences |

## What the engine cannot do here

- **A waiting list row does not show what the records show.** The agent's table has seven columns with Mark last; the engine keeps at most three cells between the first two and the mark (`lib/cases.js`, `parseGapTable`, line 221), so the sixth cell, the system's sentences, is dropped from the row. The clock start and weeks show; the sentences are in the summary and under "The draft as the agent wrote it".
- **A row of its own for a flagged patient shows its empty lines.** A flag row on a waiting list or a huddle prints "-" against each label; the engine has no setting to hide an empty line.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A kind's count shows a zero for each of its marks** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: met, not met, disagree and rules silent for a referral and a discharge review; records disagree and rules silent for a waiting list; the four levels, disagree and rules silent for a huddle.
- **A case shows one chip**, the first flag that fits.
- **The answer box of a waiting case has one label for every kind**: "What was settled or sent".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags` with `matches`, `case.foldOnPhone`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/healthcare/desks/patient-access-flow/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
REFERRAL_TRIAGE_AGENT_ID=<id of Referral Triage> \
WAITING_LIST_AGENT_ID=<id of Waiting List Validation> \
DISCHARGE_READINESS_AGENT_ID=<id of Discharge Readiness Review> \
CAPACITY_HUDDLE_AGENT_ID=<id of Capacity Huddle Summary> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Referral`, `Waiting list`, `Discharge readiness` or `Capacity huddle`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `REF-6101:`, `Orthopaedics:` or `30 Nov 2026:`). Each follows its agent's Output section and the right answers of the invented organisation's scenario list, and every id, date, figure and sentence of the system in it is what the organisation returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/healthcare/desks/patient-access-flow/desk.config.json PORT=8642 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8642`, `PORT=8641`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the organisation's systems send it to `POST /api/intake` with the intake token: the access system when a referral is received and each Monday for each waiting list, the inpatient system when an expected date of discharge is set or moved to today or tomorrow and each morning for the huddle. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8641 and the stand-in on 8642: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-three demo cases in the order of the queue, with their rows, marks and proposals, each checked against the access and inpatient sections of the invented organisation's scenario list and against what the organisation returns; the flag chips and flag rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with the three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; and a reload.

The first run passed 9 of 14 scenarios that ran (417 of 429 checks); the failures were wrong expectations in the test script, and the last scenario did not run. After the design review the settings changed: the huddle's buttons in the same order as the waiting list's, the huddle's count of marks in level order, a shorter search hint, the patient no longer named twice in the head of a case, a service written with a capital letter in the register, "Entered by hand" on a case the system does not hold, and a date no longer written twice in a referral's items. The final run passed all 15 scenarios (457 checks), with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform; the system's sentences in a waiting list row, which wait on the engine (see above).

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-three demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
