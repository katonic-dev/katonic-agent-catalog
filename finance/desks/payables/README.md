# Payables desk

The settings folder that turns the Katonic case desk into the payables desk of a company's finance team. Four kinds of case sit in one queue: the three-way match of a vendor invoice, the check of a vendor's request to change its bank details, the review of an expense claim, and the review of a payment run. Each kind goes to its own agent. A member of the finance team decides.

Tarnwell Group (an invented company), its vendors, staff, purchase orders, invoices, bank change requests, expense claims and payment runs are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Vendor invoice | [Invoice Three-Way Match](../../agents/invoice-three-way-match/README.md) | The invoice as held, with its purchase order, goods receipts and delivery notes | One row for each invoice line, then the tax, the duplicate checks, the purchase order's approver and the entity, by the payables rules AP-1 to AP-9 | The accounts payable officer |
| Bank change request | [Vendor Bank Change Check](../../agents/vendor-bank-change-check/README.md) | The request as held, with the account on file, the account asked for and the callback | The change asked in a row of its own, then one row for each vendor rule VB-1 to VB-9. Only the last four digits of an account are shown | The vendor master team lead |
| Expense claim | [Expense Claim Review](../../agents/expense-claim-review/README.md) | The claim as held, with its lines, receipts and company card lines | One row for each line, each day with meals, the approver and the split check, by the expense policy EX-1 to EX-8 | The expenses team lead |
| Payment run | [Payment Run Review](../../agents/payment-run-review/README.md) | The run of a date, with its payments and cash records | One row for each payment by vendor, each control point after its payment, and the run total last, by the run rules RN-1 to RN-7 | The finance controller |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Match vendor invoice INV-7301.", "Check bank change request BCR-7401.", "Review expense claim EXP-7501." or "Review the payment run for 1 Dec 2026." The agent reads the record itself from the company's payables system.

## What the desk does not do

A decision on this desk records that a member of the finance team accepts, sends back or sets aside the agent's draft, and nothing more. It approves, posts and pays no invoice, changes no bank detail, holds no payment, approves and pays no expense claim, releases no run, removes no payment, writes to no vendor, requester or claimant, and calls no one. The desk calls no change operation of the company. "Approve for payment" records that the accounts payable officer approves the invoice in the payables system; "Accept the check" records that the vendor master team lead changes or refuses the details there; "Approve the claim" records that the review is accepted and the claim is approved there; "Ready to release" records that the finance controller releases the run there. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the nearest due date, the oldest request, the oldest claim, and the nearest run. Each line has the title (the id and the vendor, the claimant or the run date), when (due, received, submitted, runs, released, or entered by hand) and the status.
- **A chip of its own**, "Control point", in blue, in the queue and in the head of a case that holds a control point: every bank change request (a bank detail change is a control point whatever else the records show), an invoice with a duplicate, a possible duplicate or an approver over the limit, a claim whose approver is the claimant or that is split across the same day, and a run with a recent bank change, an open change request or a vendor invoice number twice. The head names the records. In the demo: INV-7303, the five bank change requests, EXP-7503 and the run of 1 Dec 2026. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "3 at a control point" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" (on a run, "The run shows") and "Rule".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Vendor invoice | matched, within tolerance, met | Quiet: grey, a tick. A figure exactly on its tolerance is within it |
| Vendor invoice, expense claim | nothing found | Quiet: grey, a dash |
| Vendor invoice | not matched | Red, a cross: over a tolerance, not on the purchase order, the tax differs, or no purchase order where one is needed |
| Bank change request | signal | Amber, an exclamation mark: a fact the rule names as a signal. A record to weigh, not a finding about who sent the request |
| Bank change request | not seen | Quiet: grey, a dash |
| Bank change request | met | Quiet: grey, a tick |
| Bank change request | not met | Red, a cross: the callback rule is not kept |
| Expense claim | within policy, met | Quiet: grey, a tick |
| Expense claim | over the limit, receipt missing, late, not met | Red, a cross: the policy is not kept |
| Payment run | clear, discount taken | Quiet: grey, a tick |
| Payment run | discount missed | Amber, an exclamation mark |
| Payment run | over the limit | Amber, an exclamation mark: the payment needs the chief financial officer as well. Not a broken rule, so no cross |
| Payment run | short | Red, a cross: the run total is more than the cash |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | does not apply | Quiet: grey, a dash |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "at a control point", "flagged as a signal", "without a receipt", "with the discount missed" and "short of cash" for five marks, so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Vendor invoice | Approve for payment | The match is accepted; the accounts payable officer approves the invoice in the payables system |
| Vendor invoice | Back to the vendor | What the vendor must correct. The case waits; the answer is added and the agent matches again |
| Vendor invoice | Back to the requester | What the requester must raise or send. The case waits |
| Bank change request | Accept the check | The check is accepted; the vendor master team lead changes or refuses the details |
| Bank change request | Call back on the number on file | Who calls and what the call is to confirm. The case waits; what the call confirmed is added and the agent checks again |
| Expense claim | Approve the claim | The review is accepted and the claim approved in the payables system |
| Expense claim | Back to the claimant | What the claimant must send or correct. The case waits |
| Vendor invoice, bank change request, expense claim | Settle a record first | The record to settle and who settles it. The case waits |
| Payment run | Ready to release | The review is accepted; the finance controller releases the run |
| Payment run | Clear the findings first | What is to be cleared or settled first, and who does it. The case waits |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on an invoice, "matched and ready to approve" marks "Approve for payment", "back to the vendor" and "back to the requester" mark their own buttons, "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button, as the accounts payable officer decides how an advance invoice is treated; on a bank change request, "no signal found" and "signals to weigh" mark "Accept the check" (the lead weighs the signals and changes or refuses the details), the callback proposal marks "Call back on the number on file", "the records disagree" marks "Settle a record first", and "the rules do not cover it" marks no button; on a claim, "within policy" marks "Approve the claim", "back to the claimant" marks its button, "a control point first" and "the records disagree" mark "Settle a record first", and "the policy does not cover it" marks no button; on a run, "ready to release" marks "Ready to release", "findings to clear first", "a control point first" and "the records disagree" mark "Clear the findings first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-five demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| INV-7303 | Line 1 matched; three control points: INV-7311 with the same vendor invoice number WF-10482, paid in the run PR-2026-11-24 (AP-5); INV-7312 with the same gross and date, on hold (AP-6); the PO's approver held AL-2, USD 5,000.00, against USD 6,200.00, USD 1,200.00 over (AP-7). A control point first |
| INV-7302 | Line 1 2.5% above the PO price; line 2 over by 45, USD 405.00; line 3 not on PO-7102, USD 180.00; tax USD 581.76 against USD 560.16, a difference of USD 21.60. Back to the vendor for a corrected invoice |
| INV-7304 | No purchase order; business advice is not on the non-PO list (AP-8 not matched); tax met; no duplicate. Back to the requester for a purchase order |
| INV-7301 | Line 1 price exactly 2.0% above the PO's, within; line 2 204 against 200 received, exactly the allowed figure, within; every check met or nothing found. Matched and ready to approve |
| INV-7305 | Line 1 disagree: 480 received by GR-7205, over by 11; 500 delivered by the delivery note DN-55812, within. The records disagree |
| INV-7306 | Line 1 rules silent: an advance payment, 0 units received; AP-2 and AP-3 cannot be applied. The rules do not cover it |
| INV-7399 | Not held: two sentences |
| BCR-7403 | Every rule met or not seen; the change of 31 Aug 2026 is 91 days before today, one over the limit; the payment on 18 Dec 2026, the 14th working day. No signal found |
| BCR-7402 | VB-5 signal: a change on 1 Sep 2026, 90 days before today, exactly on the limit; VB-4 not seen, the payment on the 6th working day. Signals to weigh |
| BCR-7404 | VB-8 disagree: the signed form gives the account ending 4471, the email text the account ending 4417; VB-1 signal, email with a form attached. The records disagree |
| BCR-7401 | VB-1, VB-3, VB-4 and VB-6 signal; VB-2 not met: the call went to a number given in the request, not to 555 0501 on file. Back to the vendor master team for a callback |
| BCR-7405 | VB-9 rules silent: a second account, not a replacement; VB-3 signal, Meridia against Ostrenia. The rules do not cover it |
| BCR-7499 | Not held: two sentences |
| EXP-7501 | Every row within policy, met or nothing found; the hotel exactly on USD 200.00; the taxi of exactly USD 25.00 has its receipt. Within policy |
| EXP-7504 | Line 2 disagree: USD 190.00 by the receipt, USD 10.00 under the limit; USD 214.00 by the company card line CCL-8801, USD 14.00 over. The records disagree |
| EXP-7503 | Two control points: the approver named is the claimant (EX-5); EXP-7503 and EXP-7513 of the same day, together USD 1,940.00 (EX-6). A control point first |
| EXP-7502 | Mileage USD 10.60 more than 212 km at USD 0.45; hotel USD 15.00 over; meals of 23 Nov 2026 USD 8.00 over; parking receipt missing. Back to the claimant |
| EXP-7505 | Line 1 rules silent: no category "home working equipment"; line 2 exactly on the monthly limit and submitted on the 60th day, in time. The policy does not cover it |
| EXP-7599 | Not held: two sentences |
| PR-2026-12-01 | Three control points: open request BCR-7401, bank change BCR-7411 19 days before, AFL-6610 twice; Orrell Castings over the limit by USD 36,400.00; the discount on INV-7322 taken on its last date; USD 256,350.00 spare. A control point first |
| PR-2026-12-03 | The discount on INV-7328 missed, USD 840.00; the run short by USD 51,962.00. Findings to clear first |
| PR-2026-11-26 | Every row clear; USD 250,000.00 exactly on the limit; the change of BCR-7414 31 days before the run, not named. Ready to release |
| PR-2026-11-24 | Run total disagree: USD 15,534.00 spare by the treasury's forecast, short by USD 6,466.00 by the bank's balance. The records disagree |
| PR-2026-11-19 | Barrowfield Tyres rules silent: the open credit note INV-7343; USD 5,400.00 as proposed, USD 4,200.00 with it set against. The rules do not cover it |
| PR-2026-11-30 | No run is proposed for 30 Nov 2026: two sentences |

## What the engine cannot do here

- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: not matched, control point, disagree and rules silent for an invoice; signal, not met, disagree and rules silent for a bank change request; over the limit, receipt missing, control point, disagree and rules silent for a claim; over the limit, discount missed, short, control point, disagree and rules silent for a run. The change asked row of a bank change request is counted as "1 at a control point" on every request.
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so invoice lines, claim lines and payments sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was sent, settled or called".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark tones, mark icons, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/finance/desks/payables/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
INVOICE_MATCH_AGENT_ID=<id of Invoice Three-Way Match> \
BANK_CHANGE_AGENT_ID=<id of Vendor Bank Change Check> \
EXPENSE_REVIEW_AGENT_ID=<id of Expense Claim Review> \
RUN_REVIEW_AGENT_ID=<id of Payment Run Review> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Vendor invoice`, `Bank change request`, `Expense claim` or `Payment run`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again. The desk's instruction adds one line: the second cell of each row starts with a capital letter, for example "Line 1", "Tax", "Callback" or "Run total".

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `INV-7301:`, `BCR-7404:`, `EXP-7503:` or `PR-2026-12-01:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/finance/desks/payables/desk.config.json PORT=8712 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8712`, `PORT=8711`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's payables system sends it to `POST /api/intake` with the intake token: when a vendor invoice, a bank change request or an expense claim comes in, and when a payment run is proposed. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8711 and a recording proxy for the stand-in on 8712: the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-five demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own measure and each case against the payables section of the invented company's scenario list; the Control point chips and rows; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of a draft; every decision on a case it fits, with three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the scenario list (324 checks) and against the agents' own test checks (135 checks), with no fault.

The first run passed 13 of 15 scenarios (627 of 638 checks): the buttons of a bank change request and an expense claim came in the wrong order, and one check of the edit box was too strict. Before and after the design review the settings changed: the decisions are listed in the order each kind shows them; the case text puts lines, records and payments under headings of their own, the terms on a line of their own, and uses shorter labels that fit the label column. The final run passed all 15 scenarios (638 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-five demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
