# Close and controls desk

The settings folder that turns the Katonic case desk into the close and controls desk of a company's finance team. Four kinds of case sit in one queue: the review of a manual journal before it is posted, the exceptions of a bank reconciliation, the intercompany reconciliation of a month, and the month-end close checklist. Each kind goes to its own agent. A member of the finance team decides.

Tarnwell Group (an invented company), its entities, staff, journals, bank accounts, statements, intercompany balances and close tasks are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Journal | [Journal Entry Review](../../agents/journal-entry-review/README.md) | The journal as held, with its lines, its approval, its documents and any delegation | One row for each of the nine checks of the ledger rules GL-1 to GL-9, in a fixed order: balance, preparer and approver, approver's limit, period, restricted accounts, supporting document, reversal, round amounts, working hours | The finance controller |
| Bank reconciliation | [Bank Reconciliation Exceptions](../../agents/bank-reconciliation-exceptions/README.md) | The statement of one account on one date, with its lines, the ledger items not yet matched and any match a person made | One row for each bank line the system did not match, each ledger item not yet on the statement, each transfer seen on one side only, each match by a person with a difference, the closing balance where it disagrees, and the unexplained difference last, by the bank rules BR-1 to BR-9 | The treasury accountant |
| Intercompany | [Intercompany Reconciliation](../../agents/intercompany-reconciliation/README.md) | The month, with the balance each entity holds on the other and the journals on the intercompany accounts | One row for each pair of the three entities, and a control point row after its pair for a journal with no link, by the intercompany rules IR-1 to IR-7 | The group reporting accountant |
| Close checklist | [Month-End Close Checklist](../../agents/month-end-close-checklist/README.md) | The checklist of a month, with its twenty tasks, their owners, due dates, states and evidence, and the lock date | One row for each task that is not plain done, the lock date task always, and the working days of the close left last, by the close rules CK-1 to CK-8 | The finance controller |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Review journal entry JE-8101.", "Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.", "Reconcile intercompany balances for October 2026." or "Check the close checklist for November 2026." The agent reads the record itself from the company's ledger.

## What the desk does not do

A decision on this desk records that a member of the finance team accepts, sends back or sets aside the agent's draft, and nothing more. It posts, approves, corrects and reverses no journal, matches and enters no bank item, says whose a receipt is to no one, settles no intercompany balance, books no charge, asks no entity to change anything, marks no close task done, names no owner, sets no lock date, writes to no one and calls no one. The desk calls no change operation of the company. "Ready to post" records that the finance controller posts the journal in the ledger; "Accept the review" records that the treasury accountant clears the items there; "Accept the reconciliation" records that the group reporting accountant decides on any entry there; "Accept the checklist" records that the finance controller chases the tasks or sets the lock date there. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the journal approved longest ago, the oldest statement (and within a date, the lowest account number), and the latest month. Each line has the title (the journal and its description, the account and its date, or the month), when (approved, statement of, month end, close day, closed, or entered by hand) and the status.
- **A chip of its own**, "Control point", in blue, in the queue and in the head of a case that holds a control point: a journal whose preparer is its approver, whose approver has no limit or is over it, or with a line on an account that takes automatic postings only; a transfer between the company's own accounts seen on one side only; an intercompany journal with no link to its other side; a lock date set while other close tasks were not done. The head names the records. In the demo: JE-8103, 1030 on 26 Nov 2026, 1035 on 27 Nov 2026, May 2026 and the close checklist of September 2026. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "2 at a control point" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule" on a journal and a bank reconciliation, "Balances and items" and "Unexplained" on an intercompany month, and "Owner, due and state" and "Dependency" on a close checklist, the agent's own column names.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Journal, close checklist | met | Quiet: grey, a tick. A total exactly on the approver's limit is met |
| Journal | not flagged, does not apply | Quiet: grey, a dash |
| Journal | error | Red, a cross: debits and credits differ, the period is locked, no document, or a reversal that names no journal |
| Journal | flag | Amber, an exclamation mark: a round amount or an entry outside working hours. A record to weigh, with no score |
| Bank reconciliation | within days, zero | Quiet: grey, a tick |
| Bank reconciliation | candidate | Amber, an almost-equal sign: the one ledger item with the identical reference, with the differences. An item to clear, not a failure |
| Bank reconciliation | entry needed | Amber, a plus sign: a fee or interest line no entry holds |
| Bank reconciliation | unknown receipt | Amber, an exclamation mark: whose it is, is not said |
| Bank reconciliation | amounts differ | Amber, a not-equal sign: a match a person made between amounts that differ. It judges no one |
| Bank reconciliation, close checklist | overdue | Red, a cross: past its last day or its due date |
| Bank reconciliation | one side only | Blue, an exclamation mark: a control point in a row of its own |
| Bank reconciliation, intercompany | unexplained | Red, a cross: a difference left that is not USD 0.00 on a bank account, or more than the tolerance on a pair |
| Intercompany | agree, explained, within tolerance | Quiet: grey, a tick. Exactly the tolerance is within it |
| Close checklist | not yet due, worked out | Quiet: grey, a dash |
| Close checklist | due today | Amber, an exclamation mark |
| Close checklist | blocked | Amber, a pause sign: the task waits on another task that is not done. Not the owner's failure, so no cross |
| Close checklist | evidence missing, no owner named | Red, a cross: the close rules are not kept |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "with an error", "at a control point", "flagged", "on one side only", "with amounts that differ", "without evidence" and "with no owner named" for seven marks, so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Journal | Ready to post | The review is accepted; the finance controller posts the journal in the ledger |
| Journal | Back to the preparer | What the preparer must correct. The case waits; the answer is added and the agent reviews again |
| Bank reconciliation | Accept the review | The review is accepted; the treasury accountant clears the items and decides when the account is reconciled |
| Intercompany | Accept the reconciliation | The reconciliation is accepted; the group reporting accountant decides on any entry |
| Close checklist | Accept the checklist | The review is accepted; the finance controller chases the tasks or sets the lock date |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a journal, "ready to post" and "flags to weigh" mark "Ready to post" (the controller weighs the flags and posts or sends back), "back to the preparer" marks its own button, "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button, as the finance controller decides how an approval under a delegation is treated; on a bank reconciliation, "reconciled" and "items to clear" mark "Accept the review" (accepting records that the accountant clears the items), "an unexplained difference to find", "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button; on an intercompany month, "the balances agree" and "differences explained" mark "Accept the reconciliation", "an unexplained difference", "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button; on a close checklist, "nothing to chase" and "tasks to chase" mark "Accept the checklist" (accepting records that the controller chases the tasks), "a control point first" and "the records disagree" mark "Settle a record first", and "the checklist does not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-eight demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| JE-8106 | Approver's limit rules silent (GL-9): Lucan Dewhirst (EMP-3011)'s own limit USD 50,000.00 is USD 68,640.00 below the journal's USD 118,640.00; approved under DL-1125, USD 150,000.00, on a day inside its dates; the matrix holds no delegation. The rules do not cover it |
| JE-8101 | Every check met, not flagged or does not apply; made by the schedule on 28 Nov 2026 at 02:00, a day that is not a working day, and not flagged for its time. Ready to post |
| JE-8102 | Balance error, difference USD 27.00; period error, posting date 31 Oct 2026 on the month lock date; no document; a reversal that names no journal, and none is offered on its amount. Back to the preparer, corrections first |
| JE-8104 | Total USD 50,000.00 exactly on the approver's limit, within; reversal of JE-8112 met; round amounts flag and working hours flag (29 Nov 2026 at 21:14, not a working day), no score. Flags to weigh |
| JE-8105 | Supporting document disagree: the journal posts USD 14,860.00, FF-SL-1126 gives USD 18,460.00, USD 3,600.00 apart. The records disagree |
| JE-8103 | Two control points: entered and approved by Idris Kellaway (EMP-3003) (GL-2); line 1 on 2000 Trade payables, automatic only (GL-5). A control point first |
| JE-8199 | Not held: two sentences |
| 1010 on 30 Oct 2026 | CHQ-004371 within days, cleared on 3 Nov 2026 as BSL-8214; unexplained USD 0.00. Reconciled |
| 1030 on 26 Nov 2026 | JE-8121, a transfer of USD 85,000.00 to 1035, one side only; unexplained USD 0.00. A control point first |
| 1010 on 27 Nov 2026 | BSL-8202 candidate, USD 45.00 apart; BSL-8203 entry needed, a fee of USD 38.50; BSL-8204 unknown receipt, USD 2,340.00; CHQ-004402 overdue, 4 working days past; CHQ-004418 within days; unexplained USD 0.00. Items to clear |
| 1015 on 27 Nov 2026 | BSL-8233 unknown receipt, USD 6,215.00; BSL-8231 amounts differ, matched by Odette Quarmby (EMP-3010), USD 150.00 apart; unexplained USD 150.00, the ledger above the bank. An unexplained difference to find |
| 1030 on 27 Nov 2026 | BSL-8251 rules silent, a payment the bank returned; unexplained USD 0.00 with it counted. The rules do not cover it |
| 1035 on 27 Nov 2026 | JE-8121, a receipt of USD 85,000.00, one side only, the same transfer from the other side. A control point first |
| 1040 on 27 Nov 2026 | BSL-8243 entry needed, a fee of USD 42.00; closing balance disagree, printed USD 168,358.80 against worked out USD 167,918.80; unexplained USD 440.00 by the printed closing, USD 0.00 by the worked-out. The records disagree |
| 1099 on 27 Nov 2026 | Not held: the system's sentence and that nothing was saved |
| October 2026 | ENT-1 and ENT-2 within tolerance, USD 100.00 left, exactly the tolerance; ENT-1 and ENT-3 agree; ENT-2 and ENT-3 unexplained, USD 600.00 left after a currency difference of USD 320.00. An unexplained difference |
| September 2026 | ENT-1 and ENT-2 agree; ENT-1 and ENT-3 explained by a charge booked in a different month; ENT-2 and ENT-3 explained by a currency difference of USD 150.00. Differences explained |
| August 2026 | ENT-1 and ENT-2 disagree: by JE-8141 the settlement was paid on 31 Aug 2026, by BSL-8261 the money left on 2 Sep 2026; unexplained cannot be told. The records disagree |
| July 2026 | ENT-1 and ENT-3 rules silent: ENT-3 disputes the charge JE-8143 and has not booked it; USD 0.00 left with it set aside, USD 18,600.00 with it counted. The rules do not cover it |
| June 2026 | Every pair agrees. The balances agree |
| May 2026 | ENT-1 and ENT-3 unexplained, USD 1,250.00; JE-8145 of ENT-3 with no link, a control point row. A control point first |
| April 2026 | Not held: the intercompany records start with May 2026 |
| November 2026 (close checklist) | CL-1 and CL-5 due today; CL-3 overdue, 2 working days past; CL-4 blocked by CL-3; CL-8 evidence missing; CL-11 no owner named; the lock date not yet set, as the rules ask; 5 working days of the close left. Tasks to chase |
| October 2026 (close checklist) | CL-15 disagree: done by the checklist, and the October reconciliation does not tie; CL-20 met. The records disagree |
| September 2026 (close checklist) | CL-20 control point: the lock date set on 6 Oct 2026 at 12:00 while CL-18 and CL-19 were not done. A control point first |
| July 2026 (close checklist) | CL-15 rules silent: whether the July reconciliation ties cannot be told. The checklist does not cover it |
| June 2026 (close checklist) | No task row; CL-20 met, set last on the close day. Nothing to chase |
| December 2026 (close checklist) | Not held: no checklist is open; its close window opens on 29 Dec 2026 |

## What the engine cannot do here

- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: error, control point, flag, disagree and rules silent for a journal; unknown receipt, overdue, one side only, amounts differ, disagree and rules silent for a bank reconciliation; unexplained, control point, disagree and rules silent for an intercompany month; overdue, blocked, evidence missing, no owner named, control point, disagree and rules silent for a close checklist.
- **The count's words are one setting for the whole desk**, so "1 rules silent", "1 unknown receipt" and "1 candidate" keep the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so journal lines, statement lines, ledger items, pairs, journals and tasks sit under headings of their own as plain lines.
- **A cell the agent leaves empty shows as a dash** (`app.js`, line 372): the agents write "-" in an empty cell, and the desk shows "Dependency -" or "Unexplained -" rather than leaving the line out.
- **A row's labels are set for a kind, not for a row**, so the last row of a close checklist, "Days of the close left", shows its sentence under "Owner, due and state".
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was corrected or settled".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/finance/desks/close-controls/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
JOURNAL_REVIEW_AGENT_ID=<id of Journal Entry Review> \
BANK_RECONCILIATION_AGENT_ID=<id of Bank Reconciliation Exceptions> \
INTERCOMPANY_AGENT_ID=<id of Intercompany Reconciliation> \
CLOSE_CHECKLIST_AGENT_ID=<id of Month-End Close Checklist> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Journal`, `Bank reconciliation`, `Intercompany` or `Close checklist`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `JE-8101:`, `1010 on 27 Nov 2026:`, `Intercompany October 2026:` or `Close checklist November 2026:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/finance/desks/close-controls/desk.config.json PORT=8722 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8722`, `PORT=8721`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's ledger sends it to `POST /api/intake` with the intake token: when a manual journal is submitted with its approval, when a bank statement arrives, when a month ends, and when a month's close window opens. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8721 and a recording proxy for the stand-in on 8722: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-eight demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own measure and each case against the ledger section of the invented company's scenario list; the Control point chips and rows, and the colour of each mark; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a draft; every decision on a case it fits, with two waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the scenario list (382 checks, no fault) and against the agents' own test checks (129 checks). One of the agents' own checks fails on a right reply: the intercompany test of October 2026, and the test of the month left empty, forbid the words "Proposal: for the group reporting accountant, a", which the right last line "Proposal: for the group reporting accountant, an unexplained difference" contains. The fault is in that agent's `tests.yaml`, not in the reply.

The first run passed 14 of 15 scenarios (746 of 755 checks): nine checks of the test script were too strict, reading an intercompany record id as a date and a bank reference as an account number. Before and after the design review the settings changed: shorter titles for the journals, the queue's dates kept whole on one line, ids in the hints kept whole, and shorter task lines in the close checklist's own text. The final run passed all 15 scenarios (755 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-eight demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
