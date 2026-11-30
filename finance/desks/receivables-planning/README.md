# Receivables and planning desk

The settings folder that turns the Katonic case desk into the receivables and planning desk of a company's finance team. Three kinds of case sit in one queue: the review of a request to set or raise a customer's credit limit, the collections list of a day with the dunning letter it drafts, and the variance commentary of a cost centre's closed month. Each kind goes to its own agent. A member of the finance team decides.

Tarnwell Group (an invented company), its entities, customers, staff, invoices, receipts, dunning letters and budgets are invented.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Credit limit | [Credit Limit Review](../../agents/credit-limit-review/README.md) | The request as held, with the credit record, the open invoices and orders, the invoices paid in the 90 days and any statement of account the customer attached | Nine rows in a fixed order, by the credit rules CR-1 to CR-9: the request, exposure, days sales outstanding, payment history, overdue, approver, new customer, credit insurance and balance | The credit controller; the approver named on the request sets the limit |
| Collections list | [Collections Prioritisation](../../agents/collections-prioritisation/README.md) | The day and the entity, or all three entities, with the accounts on the list | One row for each overdue account in the system's order, a control point row after its account, then each account the rules leave out and each payment short within the tolerance, by the collections rules DN-1 to DN-9. For the account first in the order, when its stage is due and its records agree, the dunning letter | The credit controller |
| Budget variance | [Budget Variance Commentary](../../agents/budget-variance-commentary/README.md) | The budget line of a cost centre and month, with its account lines, the explanations on record, any stop override and any revision memo | One row for each account line in account order and the cost centre total last, by the budget rules BV-1 to BV-7, then a short commentary from the records only | The finance business partner |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, and "Writing the letter" or "Writing the commentary" where the agent has one, so the two stay in step. The case carries the message the agent's own tests send: "Review credit limit request for CUS-601.", "Prepare the collections list for Tarnwell Distribution (ENT-2) for 30 Nov 2026." or "Write the variance commentary for cost centre CC-115 for October 2026." The list of all three entities carries "Prepare the collections list for all three entities for 30 Nov 2026.", the agent's test message with the day written out in place of "today". The agent reads the record itself from the company's receivables system.

## What the desk does not do

A decision on this desk records that a member of the finance team accepts, sends back or sets aside the agent's draft, and nothing more. It sets, raises and extends no credit limit, contacts no customer, sends no dunning letter and records none as sent, writes off no balance and no shortfall, changes no invoice, approves no credit note, changes no budget, enters no revision, records no override and sends the commentary to no one. The desk calls no change operation of the company, `send_dunning_letter` included. "Accept the review" records that the credit controller has read the review; the approver named on the request sets the limit in the receivables system. "Approve the letter" records the credit controller's approval; the letter is sent in the credit controller's name after approval, by the workflow that wraps the agent, outside this desk. "Decline, no letter goes" records that no letter goes from the list. "Accept the commentary" records that the commentary is accepted; the finance business partner decides what goes to the budget holder. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the oldest request, the latest list (the Monday run of all three entities first), and the cost centres in order. Each line has the title (the customer, the list, or the cost centre and month), when (asked, list of, month end, closes, or entered by hand) and the status.
- **A chip of its own**, "Control point", in blue, in the queue and in the head of a case that holds a control point: an approver named whose credit authority is below the limit asked or who asked for it, a credit note with no approval recorded, and a stop line over budget. The head names the record. In the demo: CUS-603, the list of all three entities and the Tarnwell Services list of 30 Nov 2026, and CC-109 for October 2026. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "4 not met" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule" on a credit limit, "Overdue and score" and "Stage due" on a collections list, and "Variance" and "Explained" on a budget variance.
- **The letter and the commentary on cards of their own** below the rows: "The letter to the customer" (Draft. Not sent.) and "The commentary for the budget holder" (Draft. Not sent.). "Edit the text" gives each a box of its own.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Credit limit | met | Quiet: grey, a tick. A figure exactly on its limit meets the rule |
| Credit limit | not met | Red, a cross: a rule not kept, with the figure over |
| Credit limit | does not apply | Quiet: grey, a dash |
| Collections list | stage due | Amber, an exclamation mark: a dunning stage falls due. Something to act on, not a failure |
| Collections list | no stage due, excluded | Quiet: grey, a dash. An account the rules leave out is not chased, and that is not a fault |
| Collections list | within tolerance | Quiet: grey, a tick. Exactly USD 5.00 short is within it; the shortfall is the credit controller's to write off |
| Budget variance | within threshold, explained | Quiet: grey, a tick. Exactly 10.0% or exactly USD 2,000.00 is within the threshold |
| Budget variance | unexplained part | Amber, an exclamation mark: a gap to follow up, not a finding about anyone |
| Budget variance | not checked, worked out | Quiet: grey, a dash |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "not met", "with a stage due", "at a control point" and "with an unexplained part", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Credit limit | Accept the review | The credit controller has read the review and accepts it; the approver named sets the limit in the receivables system |
| Credit limit | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent reviews again |
| Collections list | Approve the letter | The credit controller approves the letter; it is sent after approval, outside this desk |
| Collections list | Decline, no letter goes | No letter goes from this list: the drafted letter is declined, or none is due |
| Collections list | Settle a record first | As for a credit limit |
| Budget variance | Accept the commentary | The commentary is accepted; the finance business partner decides what goes to the budget holder |
| Budget variance | Follow up first | What is to be explained or settled first (the unexplained part, the stop line or the revision memo) and who answers. The case waits; the answer is added and the agent writes again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a credit limit, "every rule met" and "rules not met to weigh" mark "Accept the review" (the credit controller weighs the rules not met and passes the review to the approver), "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button, as the credit controller decides how a temporary limit is treated; on a collections list, "a letter is drafted" marks "Approve the letter", "no letter is due" marks "Decline, no letter goes", "a control point first" and "the records disagree" mark "Settle a record first" (the list of all three entities holds a letter and a control point: the control point comes first, and the letter can still be approved), and "the rules do not cover it" marks no button; on a budget variance, "fully explained" marks "Accept the commentary", "unexplained variance to follow up", "a control point first" and "the records disagree" mark "Follow up first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The nineteen demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| CUS-604 | Balance disagree: USD 21,500.00 open by the system, USD 12,000.00 by the customer's statement of 25 Nov 2026, which says SI-9111 was paid on 24 Nov 2026 by EHT-5521, which no receipt holds; exposure, days sales outstanding and overdue met each way; opened 30 May 2026, 6 months today, not new. The records disagree |
| CUS-602 | Days sales outstanding 64.3, 19.3 over 45; 4 late payments; SI-9103 65 days past due; the limit asked USD 5,000.00 over the insurance cap: four rules not met. Rules not met to weigh |
| CUS-601 | Every rule met; exposure USD 57,000.00, headroom USD 3,000.00; SO-9302 prepaid in full counts nothing (with it USD 69,000.00). Every rule met |
| CUS-603 | Approver control point: Halla Prothero (EMP-3012), the credit controller, holds credit authority up to USD 50,000.00, USD 40,000.00 below the limit asked; 60.0 days and 60 days past due each exactly on the limit, met. A control point first |
| CUS-605 | Request rules silent: a temporary limit of USD 45,000.00 for 60 days; new customer not met, new until 12 Jan 2027, USD 25,000.00 over USD 20,000.00. The rules do not cover it |
| CUS-699 | Not held: two sentences |
| All entities on 30 Nov 2026 | Fourteen rows: CUS-602 stage due, a final notice; CUS-617 rules silent; CUS-610 disagree; credit note SI-9123 of CUS-616 a control point; three accounts excluded; CUS-611 within tolerance. The final notice to CUS-602. A control point first |
| ENT-1 on 30 Nov 2026 | CUS-617 rules silent: USD 9,500.00 of SI-9124 disputed; CUS-618 14 days past due, no stage due; CUS-611 USD 5.00 short, within tolerance. No letter. The rules do not cover it |
| ENT-2 on 30 Nov 2026 | CUS-602 stage due, a final notice, fee USD 50.00, pay by 7 Dec 2026; CUS-620 after a final notice; CUS-615's letter 13 days old; CUS-606 and CUS-609 excluded. The letter: total now due USD 36,550.00. A letter is drafted |
| ENT-3 on 30 Nov 2026 | CUS-610 disagree: net 45 by the register, net 30 printed; credit note SI-9123 a control point; CUS-616, CUS-612 and CUS-603 stage due; CUS-607 excluded. No letter. The records disagree |
| ENT-2 on 23 Nov 2026 | CUS-602 no stage due, DUN-9202 13 days old; CUS-609 stage due further down. No letter. No letter is due |
| All entities on 7 Dec 2026 | A day ahead: the system's sentence and that nothing was saved |
| CC-105 October 2026 | 6900 rules silent: an actual of USD 1,480.00 on an account with no budget line; 6400 explained. The rules do not cover it |
| CC-109 October 2026 | 6400 control point: 44.0% over a stop line, the override OVR-109-6400 recorded by Leopold Harnett (EMP-3024), none by the finance controller; 6300 USD 1,320.00 unexplained. A control point first |
| CC-115 October 2026 | 6150 USD 1,200.00 unexplained; 6400 exactly 10.0%, not commented; 6450 explained. Unexplained variance to follow up |
| CC-117 October 2026 | 6350 and 6400 explained; 6150 exactly USD 2,000.00, not commented; 6500 not checked. Fully explained |
| CC-123 October 2026 | 5000 disagree: the budget line and RM-CC123-1016, not entered; 6350 more than 10.0% under but not more than USD 2,000.00. The records disagree |
| CC-115 November 2026 | Not closed: the system's sentence and that nothing was saved |
| CC-199 October 2026 | Not held: two sentences |

## What the engine cannot do here

- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: not met, control point, disagree and rules silent for a credit limit; stage due, control point, disagree and rules silent for a collections list; unexplained part, control point, disagree and rules silent for a budget variance.
- **The count's words are one setting for the whole desk**, so "1 rules silent" and "2 does not apply" keep the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so invoices, orders, accounts, account lines and explanations sit under headings of their own as plain lines.
- **A cell the agent leaves empty shows as a dash** (`app.js`, line 372): the agents write "-" in an empty cell, and the desk shows "Stage due -" or "Explained -" rather than leaving the line out.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or explained".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the letter and the commentary, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/finance/desks/receivables-planning/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
CREDIT_REVIEW_AGENT_ID=<id of Credit Limit Review> \
COLLECTIONS_AGENT_ID=<id of Collections Prioritisation> \
VARIANCE_AGENT_ID=<id of Budget Variance Commentary> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Credit limit`, `Collections list` or `Budget variance`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `CUS-601:`, `ENT-2 on 30 Nov 2026:` or `CC-115 October 2026:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved or sent.

```bash
DESK_CONFIG=../katonic-agent-catalog/finance/desks/receivables-planning/desk.config.json PORT=8731 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8731`, `PORT=8732`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's receivables system sends it to `POST /api/intake` with the intake token: when a credit limit request is logged, when the Monday 08:00 collections run starts, and when a month's budget lines can be commented on. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8732 and a recording proxy for the stand-in (port 8731 was held by another program at the time, so the proxy took a named pipe): the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the nineteen demo cases in the order of the queue, with their rows, marks, proposals, the button each proposal marks and the letter and commentary cards, each row set against the company's own measure and each case against the receivables section of the invented company's scenario list; the Control point chips and rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the commentary; every decision on a case it fits, with two waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat, and no send of a letter. Before the browser, a script set every canned reply against the scenario list (573 checks) and against the agents' own test checks (114 checks), with no fault.

The first run passed 13 of 15 scenarios (534 of 535 checks): the phone scenario opened a case the test had already closed, which the queue hides, and stopped there, so the reload scenario did not run. After the design review the settings changed: the case text uses shorter labels that fit the label column and names every account on a list, including one paid short; the row labels are shorter; the letter and the commentary are set out in paragraphs. The final run passed all 15 scenarios (567 checks), with no console error, page error or failed request, and left the desk's port free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The nineteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
