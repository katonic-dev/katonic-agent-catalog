# Pay and time desk

The settings folder that turns the Katonic case desk into the pay and time desk of a company's HR team. Four kinds of case sit in one queue: a leave request, a payroll change, the closed time sheets of a week, and the variable pay results of a closed quarter. Each kind goes to its own agent. A line manager, the payroll officer or the reward manager decides.

Tarnwell Group (an invented company), its entities, staff, leave requests, payroll changes, time sheets and variable pay results are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Leave request | [Leave Request Check](../../agents/leave-request-check/README.md) | The request as held: the employee, the leave type, the first and last day, when it was submitted, the approver named, the evidence as its category | One row for each leave rule LR-1 to LR-8 in order, then a personal data point row for a note withheld | The line manager, or the approver a block list names |
| Payroll change | [Payroll Change Review](../../agents/payroll-change-review/README.md) | The change as received: the component, the old and new amount, the dates, the back pay entered, the reason and its record, the submitter and the approver named | One row for each payroll rule PC-1 to PC-7 in order, then a control point row when the approver is the employee changed or the submitter, then a personal data point row | The payroll officer; the approver named approves the change |
| Time sheets | [Timesheet and Overtime Exceptions](../../agents/timesheet-and-overtime-exceptions/README.md) | The week, its closed time sheets and its public holidays | One row for each exception against the time rules TO-1 to TO-7, an overtime to pay row for each time sheet with overtime, and rows for a disagreement, a silence and a note withheld | The line manager and payroll |
| Variable pay | [Variable Pay Check](../../agents/variable-pay-check/README.md) | The quarter, the plan, the payment date and the results | One row for each result that needs a look against the plan rules VP-1 to VP-8, and a personal data point row after its result | The reward manager |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Check leave request LV-5501.", "Review payroll change PCH-6101.", "Review time sheets for the week of 23 Nov 2026." or "Check variable pay results for the third quarter of 2026."; a time sheet or a result asked by id carries "Review time sheet TS-5699." or "Check variable pay result VPR-6299.". The agent reads the record itself from the company's people or payroll system.

## What the desk does not do

A decision on this desk records that a line manager, the payroll officer or the reward manager accepts, sends back or sets aside the agent's draft, and nothing more. It approves, refuses and changes no leave, approves and applies no pay change, moves no change to another payroll month, approves no overtime, corrects no time sheet, changes no variable pay result, approves no discretionary change and pays nothing. It sends nothing to an employee. The desk calls no change operation of the company. "Accept the check" on a leave request records that the line manager has read the check; the line manager, or the approver a block list names, decides on the leave in the people system. "Ready for the payroll" records the payroll officer's view; the approver named approves the change and the payroll officer applies it in the payroll system. "Accept the exceptions" records that the line manager and payroll accept the week's exceptions and clear them before payroll. "Accept the check" on a quarter records that the reward manager accepts the check and corrects or releases the results before payment. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the leave that starts first, the oldest payroll change, the latest week and the latest quarter. Each line has the title (the record or the period and a few words), when (from, received, ended, closed, or entered by hand) and the status.
- **A chip of its own**, in blue, in the queue and in the head of a case that holds a control or personal data point: "Control point" (an approver who is the employee changed), "Personal data" (a note the system withheld as holding personal details) and "Control and personal data" (a discretionary change with no approval recorded, and a leave given only as its category with a note withheld, in one quarter). In the demo: LV-5503, PCH-6102, PCH-6105, the week of 23 Nov 2026 and the third quarter of 2026. The chip names records only and accuses no one. A closed case shows no chip.
- **No protected trait** on any screen, and a medical or family detail only as its category: "sick leave, certificate not held", "care of a dependant", "family circumstances", "long-term leave".
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "6 to clear" on a week shows only its exceptions, and "Show all rows" brings the rest back. A row's lines read "The request shows" and "Source" on a leave request, "The change shows" and "Source" on a payroll change, "The sheet shows" and "Rule" on a week of time sheets, and "The records show" and "Rule" on a quarter.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Leave request, payroll change | met | Quiet: grey, a tick. A figure exactly on its limit meets the rule |
| Leave request, payroll change | not met | Red, a cross: a rule not kept, with the system's figure |
| Leave request, payroll change | does not apply | Quiet: grey, a dash |
| Time sheets | exception | Red, an exclamation mark: a time rule broken, for the line manager to clear before payroll. No reason is given for any time |
| Time sheets | overtime to pay | Quiet: grey, a plus. Overtime with its split and pay, for payroll; not a fault |
| Time sheets | no exception | Quiet: grey, a tick. One row naming every time sheet of a week with nothing to report |
| Variable pay | agrees | Quiet: grey, a tick. A payout exactly on the cap agrees |
| Variable pay | difference | Red, a cross: the stated payout differs from the system's |
| Variable pay | not eligible | Amber, an exclamation mark: a leaver not employed on the payment date. A fact of the plan, not a finding about the person |
| Variable pay | approval missing | Blue, an exclamation mark: a discretionary change with no approval recorded |
| Payroll change | control point | Blue, an exclamation mark: the approver named is the employee changed, in a row of its own. It names the record only and no motive |
| Every kind | personal data point | Blue, a dot: a note withheld, or a leave given only as its category. Never read and never described |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "not met", "in disagreement", "with the rules silent", "with personal data", "at a control point", "to clear", "with overtime to pay", "with a difference" and "with no approval", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Leave request | Accept the check | The line manager has read the check; the line manager, or the approver a block list names, approves or refuses the leave in the people system |
| Leave request | Back to the employee | What the employee is to supply or change, asked as its category only. The case waits; the answer is added and the agent checks again |
| Payroll change | Ready for the payroll | The payroll officer finds the change ready; the approver named approves it and the payroll officer applies it |
| Payroll change | Back to the submitter | What the submitter is to correct. The case waits; the corrected change is added and the agent reviews again |
| Time sheets | Accept the exceptions | The line manager and payroll accept the exceptions and clear them before payroll |
| Variable pay | Accept the check | The reward manager accepts the check and corrects or releases the results before payment |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a leave request, "every rule met" and "a rule not met" mark "Accept the check" (the line manager weighs the rule not met and refuses or passes the request to the approver a block list names), "back to the employee for the evidence" marks "Back to the employee", "the records disagree" marks "Settle a record first", and "the rules do not cover it" marks no button. On a payroll change, "ready for the payroll" marks "Ready for the payroll", "back to the submitter" marks "Back to the submitter", "a rule not met" (the band, the approver's limit or the approver, with its control point) and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button. On a week of time sheets, "no exceptions", "exceptions to clear before payroll" and "overtime to pay as approved" mark "Accept the exceptions", "the records disagree" marks "Settle a record first", and "the rules do not cover it" marks no button. On a quarter, "every result agrees" and "results to correct before payment" mark "Accept the check", "the records disagree" marks "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-four demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| LV-5503 | Sick leave 12 Nov to 19 Nov 2026: LR-1 disagree, by LV-5503 5 working days with Charter Day, 16 Nov 2026 not counted, by TS-5615 4; LR-5 met under both, the category only; a note withheld. The records disagree |
| LV-5504 | Family care leave 2 Dec to 4 Dec 2026: LR-5 not met, 3 working days, the statement of the need not held, "care of a dependant". Back to the employee for the evidence |
| LV-5501 | Annual leave 14 Dec to 23 Dec 2026: every rule met; balance after minus 2.0, inside minus 3.0; 4 at work on 21 Dec and 22 Dec 2026, exactly the minimum. Every rule met |
| LV-5502 | Annual leave 16 Dec to 22 Dec 2026: LR-6 not met, block days with an approver the list does not name; LR-7 not met on 18 Dec 2026, 2 at work against 3; 17 Dec exactly 3, met. A rule not met |
| LV-5505 | Part-time annual leave: LR-2 rules silent, the balance cannot be told. The rules do not cover it |
| LV-5599 | Not held: two sentences |
| PCH-6101 | Every rule met; received 20 Nov 2026 at 18:00, exactly the cut-off, November 2026 payroll; back pay 300.00, difference 0.00. Ready for the payroll |
| PCH-6103 | Shift allowance with no end date (PC-2 not met); back pay 150.00 by the system, 300.00 entered (PC-3 not met); after the cut-off, December 2026 payroll, not an error. Back to the submitter |
| PCH-6104 | PC-2 and PC-3 disagree: effective 1 Nov 2026 by the change, 1 Dec 2026 by PRM-6104. The records disagree |
| PCH-6102 | PC-1 not met, 2,000 over the band, 109.1%; PC-5 not met and a control point row: the approver named is the employee changed. A rule not met |
| PCH-6105 | A salary advance: PC-2 rules silent; the reason as its category only; a note withheld. The rules do not cover it |
| PCH-6199 | Not held: two sentences |
| Week of 23 Nov 2026 | Six exceptions (TS-5602 rest, TS-5603 over 48 and not pre-approved, TS-5604 late entry and early exit, TS-5605 missing day), three overtime to pay rows, TS-5606 disagree, TS-5607 rules silent, a note withheld; TS-5601's start inside the grace and overtime exactly at the threshold take no exception. Exceptions to clear before payroll |
| Week of 16 Nov 2026 | TS-5615 disagree with LV-5503 on 19 Nov 2026; TS-5616 8 h 00 on Charter Day at 2.0, 240.00; no missing day. The records disagree |
| Week of 9 Nov 2026 | TS-5617 exactly 48 h 00, not over the limit; 6 h 00 at 1.5 and 2 h 00 at 2.0, 208.00. Overtime to pay as approved |
| Week of 2 Nov 2026 | One row, three time sheets, no exception. No exceptions |
| Week of 30 Nov 2026 | Not ended: the system's sentence and that nothing was saved |
| TS-5699 | Not held: two sentences |
| Third quarter of 2026 | VPR-6201 exactly on the cap, agrees; VPR-6202 and VPR-6203 differences; VPR-6204 not eligible; VPR-6205 approval missing; VPR-6206 disagree; VPR-6207 rules silent and a personal data point. Results to correct before payment |
| Second quarter of 2026 | VPR-6220 rules silent, a move out of the plan. The rules do not cover it |
| First quarter of 2026 | VPR-6230 disagree with the receivables extract. The records disagree |
| Fourth quarter of 2025 | One row, four results, agrees; VPR-6241 at exactly 80.0% paid 50%. Every result agrees with the plan |
| Fourth quarter of 2026 | Not closed: the system's sentence and that nothing was saved |
| VPR-6299 | Not held: two sentences |

## What the engine cannot do here

- **Hours such as "4 h 00" can break across lines** (`app.js`, `withIds`, line 187): ids, dates and amounts are kept whole, hours are not, so on a phone "4 h 00" can end one line and start the next.
- **A case not held, a week not ended or a quarter not closed still shows the buttons of its kind** (`app.js`, line 796, the buttons follow the kind). The person sends it back or removes it.
- **A row is named by the agent's first cell only**, so a leave or payroll row reads "LR-1" or "PC-4" with no words for the rule; the rule's words are in the agent's sentence and in the instruction.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero.
- **The count's words are one setting for the whole desk**, so "met" and "not applying" read the same on every kind.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them, and the two "Accept the check" decisions keep their own ids and statuses.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), and a long label wraps in its column, so the labels are kept short.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **The answer box of a waiting case has one label for every kind**: "What was supplied, corrected or settled".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with `matches`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/hr/desks/pay-time/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
LEAVE_AGENT_ID=<id of Leave Request Check> \
PAYROLL_CHANGE_AGENT_ID=<id of Payroll Change Review> \
TIMESHEET_AGENT_ID=<id of Timesheet and Overtime Exceptions> \
VARIABLE_PAY_AGENT_ID=<id of Variable Pay Check> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Leave request`, `Payroll change`, `Time sheets` or `Variable pay`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `LV-5501:`, `PCH-6101:`, `Week of 23 Nov 2026:` or `Third quarter of 2026:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/hr/desks/pay-time/desk.config.json PORT=8751 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8751`, `PORT=8752`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's people or payroll system sends it to `POST /api/intake` with the intake token: when a leave request or a pay change is submitted, when the Monday 07:00 time sheet run starts for the week before, and when the variable pay run starts on the fifth working day after a quarter closes. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with a recording proxy for the stand-in on port 8751 and the desk on port 8752: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-four demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own measure; the chips and the control and personal data rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the pay and time sections of the invented company's scenario list (559 checks, with 27 notes of the scenario's own that the system's row sentence does not carry, each found in the company's read) and against the agents' own test checks (148 checks), with no fault.

The first run passed 13 of 15 scenarios (671 of 673 checks): two checks of the test itself were wrong (one read `send_back` as a send, one did not allow for the stand-in's own first line). After the design review the settings changed: shorter labels in the case text and on the rows so none wraps, a shorter search hint, a queue line that keeps its date on one line, a shorter title for a quarter, and count words that read the same for one row or several. The final run passed all 15 scenarios (673 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-four demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
