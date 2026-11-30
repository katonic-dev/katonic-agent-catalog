# Revenue cycle desk

The settings folder that turns the Katonic case desk into the revenue cycle desk of a hospital and clinic network. Four kinds of case sit in one queue: the check of a prior authorisation request for a booked procedure, the review of a claim the payer has denied in part or in full, the review of a coding query a coder raised with a clinician, and a letter to a patient who asked about a bill. Each kind goes to its own agent. An officer, a manager or a team leader decides.

Halverne Health (an invented organisation), its patients, practitioners, payers, requests, claims, coding queries and bills are invented. Nothing on this desk is clinical advice.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Prior authorisation | [Prior Authorisation Check](../../agents/prior-authorisation-check/README.md) | The request as booked | Sets the request against the payer's rules PR-1 to PR-9, one row for each measure the revenue system gives: the coverage on the planned date, whether authorisation is needed or already satisfied, each document, the referral's procedure, the window, the units, a patient who pays for themselves and a reply from the payer, and the register's flag in a row of its own | The authorisation officer |
| Claim denial | [Claim Denial Review](../../agents/claim-denial-review/README.md) | The claim and the payer's response | For each claim line: the payer's reason, the amount, the track and what the organisation's records show against the reason under DN-1 to DN-7, then the filing limit and the register's flag | The billing officer |
| Coding query | [Coding Query Review](../../agents/coding-query-review/README.md) | The query as raised | The coder's question, then each item the system measures under CO-1 to CO-6: the query, overdue, overtaken, the answer of record, each document with its state and each code with what the code table requires | The coding manager |
| Letter to a patient | [Patient Bill Explanation](../../agents/patient-bill-explanation/README.md) | The bill and the patient's question | Each bill line, then BL-1 to BL-7 and the patient's question, set against what the records show, and a plain letter to the patient | The billing team leader |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in the agent's own words and repeats the Output section of the agent's `instructions.md`. The case carries the message the agent's own tests send, for example "Check prior authorisation PA-8101.", "Review the denial on claim CLM-8201.", "Review coding query CQ-8401." or "Explain bill BIL-8501." The agent reads the record itself from the organisation's revenue system.

## What the desk does not do

A decision on this desk records that an officer, a manager or a team leader accepts, sends back or sets aside the agent's draft, and nothing more. It sends no authorisation request to a payer, appeals, corrects, resubmits and writes off no claim, changes no amount, closes and chases no coding query, assigns no code, replaces no clinician's answer and sends no letter. The desk calls no change operation of the organisation, `send_patient_letter` included. "Ready to send" records that the authorisation officer sends the request to the payer from the revenue system; "Appeal", "Correct and resubmit" and "Accept the adjustment" record that the billing officer acts on the claim there; "Accept the review" records that the coding manager closes or chases the query and the coder assigns the code from the clinician's documentation; "Approve the letter" records that the billing team leader approves the letter, and the team leader then sends it from the revenue system. Nothing here is clinical advice. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the nearest planned date, the nearest last date for an appeal or a corrected claim, the oldest query and the oldest question. Each line has the title (the id and a few words), when (planned, last date or limit passed, raised, asked, or entered by hand) and the status.
- **A chip of its own**, "Vulnerability flag", in blue like the flagged patient's row, in the queue and in the head of a case where the patient has the register's flag. The head gives the register's reason. In the demo: PA-8104 (PAT-1153), CLM-8204 (PAT-1159) and BIL-8503 (PAT-1167). A "Safeguarding flag" chip is set up for a case entered by hand. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "1 incomplete" and "1 pended" shows only those rows, and "Show all rows" brings the rest back. A row's lines carry the labels of its kind: "The records show", "Rule", "Source"; "The records show", "Payer's reason", "Amount"; "The records show", "Source"; "The record shows", "Source".
- **A card for the letter** on a letter to a patient: "The letter to the patient", under the rows, set for reading, with "Draft. Not sent." beneath its title. "Edit the text" gives the letter a box of its own.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Prior authorisation | met, satisfied, complete | Quiet: grey, a tick |
| Prior authorisation | needed | Quiet: grey, a dot: a fact of the payer's rules, not a finding |
| Prior authorisation | not needed, does not apply | Quiet: grey, a dash |
| Prior authorisation | not met, incomplete, missing | Red, a cross: the rule or the document is not kept |
| Prior authorisation | pended | Amber, an exclamation mark: the payer asked for more and the request stays open |
| Claim denial | paid, in time | Quiet: grey, a tick |
| Claim denial | records contradict | Amber, an exclamation mark: the records show something against the denial, and the row gives the step |
| Claim denial | records support | Neutral, an equals sign: the records bear the denial out |
| Claim denial | limit passed | Red, an exclamation mark: the limit for an appeal has passed, not a failed check, so no cross |
| Coding query | answered | Quiet: grey, a tick |
| Coding query | not overdue, final, amended, recorded | Quiet: grey, a dot |
| Coding query | open | Neutral, a dot |
| Coding query | overdue, overtaken, preliminary | Amber, an exclamation mark |
| Letter to a patient | in the letter, followed | Quiet: grey, a tick |
| Letter to a patient | does not apply | Quiet: grey, a dash |
| Letter to a patient | not yet | Amber, an exclamation mark: the payer has not finished |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |
| Prior authorisation, claim denial, letter | recorded | Blue, a dot: a patient who pays for themselves, the patient's question, or a flagged patient. A record, not a judgement |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Prior authorisation | Ready to send | The check is accepted; the authorisation officer sends the request to the payer |
| Prior authorisation | Back to the clinic | What the clinic must send or settle. The case waits; the answer is added and the agent checks again |
| Prior authorisation | Not needed | No request goes to the payer for this booking |
| Claim denial | Appeal | The billing officer appeals the denial by the last date |
| Claim denial | Correct and resubmit | The billing officer corrects the claim and sends it again by the last date |
| Claim denial | Accept the adjustment | The billing officer accepts the payer's adjustment; an amount carried under the contract is never billed to the patient |
| Coding query | Accept the review | The coding manager closes or chases the query; the coder assigns the code |
| Coding query | Settle a record first | The record to settle and who settles it. The case waits |
| Letter to a patient | Approve the letter | The billing team leader approves the letter and sends it from the revenue system |
| Letter to a patient | Decline the letter | The draft is not to be sent; nothing is sent and the bill is unchanged |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a prior authorisation, "the records disagree" marks "Back to the clinic", as the clinic settles which procedure is meant, and "the rules are silent" marks no button, as the officer decides whether to ask the payer; on a claim denial, "the records disagree" and "the rules are silent" mark no button, as the billing officer settles the record or asks the payer first; on a coding query, "still open", "answered" and "overtaken" mark "Accept the review" and "the records disagree" and "the rules are silent" mark "Settle a record first"; on a letter, every proposal marks "Approve the letter", the holding letter, the letter that leaves a line out and the letter that promises nothing included. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-seven demo cases

In the order of the queue. Every figure is what the invented organisation returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| PA-8105 | PR-5 disagree: REF-6194 gives HX-PE420 gastroscopy, PA-8105 gives HX-PE425 colonoscopy; PR-2 needed for both. The records disagree |
| PA-8104 | PR-8 recorded: PAT-1153 pays for themselves; PR-5 met; the other rules do not apply; PAT-1153's row of his own. Not needed |
| PA-8103 | PR-3 satisfied: PA-8113 has 5 sessions left after 3 used, 4 asked; PR-6 met. Not needed |
| PA-8102 | PR-9 pended: ORG-501 asked for a signed physiotherapy assessment and the request stays open; PR-4 incomplete; PR-1 met on the coverage's last day; PR-7 met, 10 of 10 sessions. Back to the clinic for documents |
| PA-8115 | PR-1 not met: COV-8002's last day was 14 Dec 2026, 1 day before the planned date. Back to the clinic for documents |
| PA-8106 | PR-2 and PR-4 rules silent: ORG-502's rules give no entry for HX-PS610. The rules are silent |
| PA-8101 | Every rule met and the four documents complete; PR-7 exactly on the limit. Ready to send |
| PA-8199 | Not held: two sentences |
| CLM-8202 | Line 1 records contradict: PA-8112 covers the date, the reference is missing from the line; the limit ends on 30 Nov 2026, 0 days left, in time. Correct and resubmit |
| CLM-8201 | Line 1 records contradict: PA-8111 covers the date and the line carries it; line 2 paid; last date 9 Dec 2026, 7 working days, Charter Day not counted. Appeal |
| CLM-8204 | Line 1 disagree: COV-8014 open, ORG-501's reply gives a last day of 31 Oct 2026; in time to 16 Dec 2026; PAT-1159's row. The records disagree |
| CLM-8203 | Line 1 records support: USD 180.00 above the agreed fee, carried under the contract; line 2 records support: CLM-8213 paid; in time to 28 Dec 2026. Accept the adjustment |
| CLM-8205 | Line 1 rules silent: TMH-990 is not in the payer's table and came with no words; the limit passed on 27 Nov 2026. The rules are silent |
| CLM-8299 | Not held: two sentences |
| CQ-8411 | Open, 10 working days: overdue. The query is still open |
| CQ-8401 | Open on its 7th working day: not overdue; raised on the amended version: not overtaken. The query is still open |
| CQ-8402 | Answered by PRC-294 on 24 Nov 2026; the automatic entry of 27 Nov 2026 does not replace it. Answered by the clinician |
| CQ-8403 | Overtaken: version 2 amended on 25 Nov 2026; version 1 preliminary. Overtaken by an amended document |
| CQ-8404 | Disagree: the answer of record says ruled out, the final discharge summary lists the blood infection. The records disagree |
| CQ-8405 | Rules silent: the code table gives no documentation requirement for HX-DF620. The rules are silent |
| CQ-8499 | Not held: two sentences |
| BIL-8503 | Balance exactly USD 200.00 opens 5 instalments of USD 33.34 and a last of USD 33.30; USD 400.00 carried under the contract; due 18 Dec 2026; the letter's first line is "Format: large print"; PAT-1167's row. Approve and send |
| BIL-8501 | Owed USD 500.00 less USD 100.00 paid: balance USD 400.00; USD 250.00 above the agreed fee not owed; USD 180.00 "not covered by the plan" owed; 5 instalments of USD 66.67 and a last of USD 66.65; due 25 Dec 2026. Approve and send |
| BIL-8504 | Line 1 disagree: the bill USD 240.00, the claim response USD 140.00; the balance cannot be told; line 2 USD 28.00 due 24 Dec 2026. The amounts disagree |
| BIL-8502 | Not yet: line 2 pended, "more information requested"; a holding letter with no balance and no due date. A holding letter |
| BIL-8505 | Self-pay, balance USD 950.00; the rules hold nothing on a reduction, and the letter promises nothing. The policy is silent |
| BIL-8599 | Not held: two sentences |

## What the engine cannot do here

- **A claim denial does not draw its filing limit row or its flagged patient's row.** The agent writes "-" in the Claim line cell of both, as its instructions ask, and the engine takes a row whose second cell starts with a dash for the table's rule line and drops it (`lib/cases.js`, `parseGapTable`, line 210). The limit is in the queue line and the head ("Last date 16 Dec 2026", "Limit passed 27 Nov 2026"), and the limit and the flag are in the summary and under "The draft as the agent wrote it"; the chip carries the flag.
- **A claim line does not show its track.** The agent's table has seven columns with Mark last; the engine keeps at most three cells between the first two and the mark (`lib/cases.js`, `parseGapTable`, line 222), so the sixth cell, the track, is dropped. The system's sentence in the first line of the row names the track.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: not met, missing, disagree and rules silent for a prior authorisation; records contradict, records support, disagree and rules silent for a claim; overdue, overtaken, disagree and rules silent for a coding query; not yet, disagree and rules silent for a letter.
- **A case not held still shows the buttons of its kind.** The engine draws a kind's decisions whatever the draft holds; the person sends it back or removes the case.
- **The letter card shows the agent's text until the decision.** After "Edit the text" the card still shows the version the agent wrote; the edited letter is kept as a new version and shown once decided, and the page says so.
- **The answer box of a waiting case has one label for every kind**: "What was settled or sent".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark tones, mark hints and row labels for each kind, `draft.sections` with one card, `draft.markIcons`, `draft.quietMarks`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with `matches`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/healthcare/desks/revenue-cycle/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
PRIOR_AUTH_AGENT_ID=<id of Prior Authorisation Check> \
CLAIM_DENIAL_AGENT_ID=<id of Claim Denial Review> \
CODING_QUERY_AGENT_ID=<id of Coding Query Review> \
BILL_EXPLANATION_AGENT_ID=<id of Patient Bill Explanation> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Prior authorisation`, `Claim denial`, `Coding query` or `Letter to a patient`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together. The desk's instructions ask for a capital first letter in the row's name; the agents' instructions allow it.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `PA-8101:`, `CLM-8204:` or `BIL-8503:`). Each follows its agent's Output section and the right answers of the invented organisation's scenario list, and every id, date, amount and sentence of the system in it is what the organisation returns for 30 Nov 2026, built by a script from the organisation's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/healthcare/desks/revenue-cycle/desk.config.json PORT=8652 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8652`, `PORT=8651`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the organisation's revenue system sends it to `POST /api/intake` with the intake token: when a procedure is booked that may need authorisation, when a claim response arrives with a denial, when a coder raises a query, and when a patient asks about a bill. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8651 and a recording proxy for the stand-in on 8652: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-seven demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each checked against the revenue section of the invented organisation's scenario list and against what the organisation returns; the letters; the flag chips and rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a letter; every decision on a case it fits, with the two waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat.

The first run passed 1 of 3 scenarios that ran (319 of 326 checks); the failures were faults in the test script, and the last twelve scenarios did not run. Before and after the design review the settings changed: each row's name starts with a capital letter, the patient is no longer named twice in the head of a case, the count of marks filters the rows so the rows to act on can be seen first, "needed" and "amended" are quiet, a shorter title for PA-8104 so "self-pay" does not break across lines, a plain label on a case the system does not hold, the payer's words in quotation marks in the case, and the flagged patient's hint in the form. The final run passed all 15 scenarios (618 checks), with no console error, page error or failed request.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform; the filing limit row, the flag row and the track of a claim denial, which wait on the engine (see above).

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-seven demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
