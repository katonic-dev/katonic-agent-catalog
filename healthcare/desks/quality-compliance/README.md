# Quality and compliance desk

The settings folder that turns the Katonic case desk into the quality and compliance desk of a hospital and clinic network. Three kinds of case sit in one queue: the review of an incident report, the check of a clinical audit sample, and the check of a credentialing file for a privileges request or renewal. Each kind goes to its own agent. A manager, a lead or an officer decides.

Halverne Health (an invented organisation), its patients, practitioners, incident reports, audit samples and credentialing files are invented. Nothing on this desk is clinical advice.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Incident | [Incident Report Review](../../agents/incident-report-review/README.md) | The incident report | Sets out from the records whether the incident was actual or a near miss, the harm level by the reporter and by the reviewer, the timeline, the contributing factors and mitigating actions as recorded, earlier incidents at the same place, the candour clock and the serious incident clock under IF-1 to IF-9, and the register's flag in a row of its own | The patient safety manager |
| Audit sample | [Clinical Audit Sample Check](../../agents/clinical-audit-sample-check/README.md) | The audit sample | Sets out each sampled record against each audit standard AS-1 to AS-9 with the result the system sets, each standard's percentage against its target, and a flagged patient in a row of their own | The clinical audit lead |
| Credentialing file | [Credentialing and Privileges Check](../../agents/credentialing-and-privileges-check/README.md) | The credentialing file | Sets out the registration, indemnity, training, case numbers, qualifications, supervised period and references against the privileges rules CP-1 to CP-9, with any item expiring within 90 days | The medical staffing officer; the credentials committee decides privileges |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in the agent's own words and repeats the Output section of the agent's `instructions.md`. The case ends with the message the agent's own tests send, for example "Review incident report INC-9101.", "Check audit sample AUD-9201." or "Check credentialing file CRD-9301." The agent reads the record itself from the organisation's quality system.

## What the desk does not do

A decision on this desk records that the patient safety manager, the clinical audit lead or the medical staffing officer accepts, sends back or sets aside the agent's draft, and nothing more. It grades no incident, sets no harm level, holds no candour conversation and sends no report to the patient safety board; it passes and fails no audit and reports no result; it grants, refuses and renews no privilege. It accepts no referral, books nothing, discharges no one, sends no request, claim, bill or letter and assigns no code. The desk calls no change operation of the organisation (`send_patient_letter` included), and saves no draft in the quality system. "Accept the review" records that the patient safety manager grades, holds the candour conversation or reports; "Accept the check" records that the clinical audit lead reports the result; "Put to the credentials committee" records that the committee decides. Nothing here is clinical advice. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top. Each line has the title (the id and a few words), the kind and when (detected, ready for checking, received, or entered by hand), and the status.
- **A chip of its own**, "Safeguarding flag" or "Vulnerability flag", in blue like its mark, in the queue and in the head of a case where a patient named in it has the register's flag. The head names the patient and the register's reason. In the demo: INC-9102 (PAT-1171), safeguarding; AUD-9203 (PAT-1186) and AUD-9205 (PAT-1190), vulnerability. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. A row's lines carry the labels of its kind: "The records show", "Rule", "Source" for an incident; "Records", "What the records show", "Source" for an audit sample; "The file shows", "Rule", "Source" for a credentialing file.
- **No card for long writing.** None of the three agents writes a letter.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Incident | actual | Neutral, a dot: a fact, not a finding |
| Incident | near miss | Quiet: grey, a dot |
| Incident, credentialing | recorded | Quiet: grey, a dot |
| Incident | not yet | Amber, an ellipsis: the reviewer has recorded no level |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Incident | due | Amber, an exclamation mark |
| Incident | overdue | Red, an exclamation mark: an action, not a failed check, so no cross |
| Incident, credentialing | met | Quiet: grey, a tick |
| Incident, credentialing | does not apply | Quiet: grey, a dash |
| Incident | counted | Neutral, a dot |
| Incident | not counted | Quiet: grey, a dot |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |
| Incident | safeguarding flag (shown "Flag on record") | Blue, a dot: a record of the register, not a judgement |
| Audit sample | compliant, target met | Quiet: grey, a tick |
| Audit sample | not compliant, missing | Red, a cross: the standard is not kept |
| Audit sample | unclear | Amber, an ellipsis: a document not final, proves neither way |
| Audit sample | not applicable | Quiet: grey, a dash |
| Audit sample | target not met | Red, an exclamation mark: for the lead to judge, nothing is failed here, so no cross |
| Audit sample | recorded (shown "Flag on record") | Blue, a dot |
| Credentialing | not met | Red, a cross |
| Credentialing | missing | Red, a cross |
| Credentialing | within 90 days | Amber, an exclamation mark: in date, does not count against the request |
| Credentialing | not a privilege | Neutral, a dot |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Incident | Accept the review | The patient safety manager grades, holds the candour conversation or sends the report |
| Incident | Settle a record first | The record to settle and who settles it. The case waits; the answer is added and the agent drafts again |
| Audit sample | Accept the check | The clinical audit lead reports the result |
| Audit sample | Back to the ward | What the ward must finish or settle. The case waits |
| Credentialing file | Put to the credentials committee | The committee decides privileges |
| Credentialing file | Back to the practitioner | What the practitioner must send or settle. The case waits |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on an incident, "the records disagree" marks "Settle a record first" and the other four proposals mark "Accept the review", as the manager decides where the framework is silent; on an audit sample, "a document not final" and "the records disagree" mark "Back to the ward", and the other three mark "Accept the check"; on a credentialing file, "documents to send" and "the records disagree" mark "Back to the practitioner", and the other three mark "Put to the credentials committee". Every decision takes a note. The server refuses a decision the kind does not offer.

## The eighteen demo cases

In the order of the queue. Every figure is what the invented organisation returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| INC-9104 | Severe by both. Serious incident report due: detected 29 Nov 2026, a Sunday; last date 1 Dec 2026, 1 working day left. Candour due by 11 Dec 2026. A serious incident to report |
| INC-9101 | Moderate by both. Candour due from 24 Nov 2026, the day detected: last date 8 Dec 2026, 6 working days left. INC-9111 counted; INC-9112 91 days before, not counted. A candour conversation due |
| INC-9103 | Harm disagree: low by PRC-247, moderate by PRC-214. Candour due if the duty applies, 10 Dec 2026. Two falls counted; INC-9116 another category. The records disagree |
| INC-9105 | A visitor, not a patient: candour and Board report rules silent; the reviewer's level not yet recorded. The framework is silent |
| INC-9102 | Near miss, no harm by both; candour does not apply; PAT-1171's flag row. Review and close |
| INC-9199 | Not held: two sentences |
| AUD-9202 | AS-4 80.0% (a gap of exactly 12 h 00 keeps it); AS-5 50.0%, AUD-9202-4 unclear, a note not final. A document not final |
| AUD-9201 | AS-1 80.0%, AS-2 60.0%, AS-3 80.0%, each against 95%: a missing form, a blank risks section, a cancelled procedure left out. A standard below target |
| AUD-9204 | AS-6 disagree for AUD-9204-2: 22 h 00 by the pharmacy system, 27 h 00 by the ward's record; 100.0% or 75.0%. The records disagree |
| AUD-9205 | AS-3 rules silent for AUD-9205-3, a form signed by her attorney; PAT-1190's flag row. The standards are silent |
| AUD-9203 | AS-6 80.0% exactly on 80% (24 h 00 exactly keeps it); AS-7 100.0%; PAT-1186's flag row. Every standard on or above target |
| AUD-9299 | Not held: two sentences |
| CRD-9303 | CP-2 not met, cover ended 18 Nov 2026; the resuscitation certificate expires today, in date, within 90 days. Documents to send |
| CRD-9302 | CP-5 not met, 27 against 30, 3 short; registration within 90 days. A requirement not met |
| CRD-9304 | CP-1 disagree: 18 Jun 2027 by the file's copy, 20 Dec 2026 by the register check. The records disagree |
| CRD-9305 | CP-1 rules silent: a registration with the Calvara Medical Board. The rules are silent |
| CRD-9301 | Every requirement met; cover to 1 Mar 2027, the 91st day, not marked; 75 colonoscopies against 75; an ultrasound certificate, not a privilege. Every requirement met |
| CRD-9399 | Not held: two sentences |

## What the engine cannot do here

- **A length of time breaks across lines.** "24 h 00" can wrap between "h" and "00"; the engine has no setting to keep a figure together.
- **The count of marks counts every mark**, background marks such as "recorded" included (`app.js`, `tally`, line 248), and **shows a zero for each mark a kind lists**, so each kind lists only the marks worth a zero: due, overdue, disagree and rules silent for an incident; target not met, not compliant, missing, unclear, disagree and rules silent for an audit sample; not met, missing, within 90 days, disagree and rules silent for a credentialing file.
- **Mark signs and quiet marks are set for the whole desk**, not per kind (`draft.markIcons`, `draft.quietMarks`): the audit flag row, marked "recorded" by its agent, takes the quiet edge of "recorded".
- **A row's name is shown as the agent writes it**, in lower case ("actuality", "registration"), as the agents' contracts give the system's words.
- **A case shows one chip**, the first flag that fits.
- **The answer box of a waiting case has one label for every kind**: "What was settled or sent".
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark labels, mark tones, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags` with `matches`, `case.foldOnPhone`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/healthcare/desks/quality-compliance/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
INCIDENT_REVIEW_AGENT_ID=<id of Incident Report Review> \
AUDIT_SAMPLE_AGENT_ID=<id of Clinical Audit Sample Check> \
CREDENTIALING_AGENT_ID=<id of Credentialing and Privileges Check> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Incident`, `Audit sample` or `Credentialing file`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `INC-9101:`). Each follows its agent's Output section and the right answers of the invented organisation's scenario list, and every id, date, figure and sentence of the system in it is what the organisation returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/healthcare/desks/quality-compliance/desk.config.json PORT=8662 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8662`, `PORT=8661`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the organisation's quality system sends it to `POST /api/intake` with the intake token: when an incident is reported, when a privileges request or renewal arrives, and on the first working day of each month for each audit sample marked ready for checking. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8661 and the stand-in on 8662: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the eighteen demo cases in the order of the queue, with their rows, marks and proposals, each checked against the quality section of the invented organisation's scenario list and against what the organisation returns; the flag chips and flag rows; which agent and which instruction each kind used, and that no change operation was called; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with the three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; and a reload.

The first run passed 9 of 11 scenarios that ran (371 of 375 checks); the failures were the test script's (it looked for the kind on a queue line, and for a waiting filter after the case had come back), and the last four scenarios did not run. After the design review the settings changed: the kind shown on each queue line, a count of marks that reads "3 not applying", and a shorter hint for the id in the new-case form, so that no id breaks across lines. The final run passed all 15 scenarios (426 checks), with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The eighteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
