# Deal desk

The settings folder that turns the Katonic case desk into the deal desk of a company's sales team. Four kinds of case sit in one queue: the check of an opportunity's record when it changes, the check of a quote submitted for checking, the deal approval of an opportunity whose quote needs a decision, and the check of an order form a customer returned. Each kind goes to its own agent. The sales operations manager, the deal desk manager or the approver the discount matrix names decides.

Tarnwell Group (an invented company), its customers, contacts, staff, opportunities, quotes and order forms are invented.

**State: written, and run against the engine's stand-in agent through the desk's own API on the engine's `main` at commit 4510e5e (382 checks, no fault). Not yet looked at in a browser, and not yet run against real agents on a platform.**

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Opportunity record | [Record Check](../../agents/record-check/README.md) | The opportunity as held: account, owner, stage, amount, close date, lead source and product lines | One row for each check, by the record rules RC-1 to RC-9: the stage fields, the close date, the amount, the stage history, the next step, the owner and the close date moves | The sales operations manager; the owner completes the record |
| Quote | [Quote Check](../../agents/quote-check/README.md) | The quote as held: account, preparer, approver named, dates, terms, its lines and the quote document sent where one is held | One row for each line against the price book, then the discount, the margin, the validity, the payment terms and the approver, by the quote rules QC-1 to QC-9 | The deal desk manager; the approver the matrix names approves a discount above 5.0% |
| Deal approval | [Deal Approval Pack](../../agents/deal-approval-pack/README.md) | The opportunity, its lines and its latest quote with the approver named | The quote, the discount, the margin, the payment terms, the terms added, the approver and the independence, by the rules DA-1 to DA-9, and the approval pack where the records allow a decision | The approver the discount matrix names |
| Order form | [Order Form Check](../../agents/order-form-check/README.md) | The form as received: the quote it accepts, the name on the form, who signed and when, the countersignature, its lines and its totals | The lines, the customer name, the signatory, the signed date, the payment terms, the deal approval, the countersignature and the clauses added, by the order form rules OFC-1 to OFC-9 | The deal desk manager |

Stalled deals, forecasts and renewals are the pipeline desk's; leads and accounts are the leads and accounts desk's.

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "Reading the opportunity" (or "Reading the quote", "Reading the order form"), "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, and for a deal approval "Writing the approval pack" too, so the two stay in step. The case carries the message the agent's own tests send: "Check opportunity OPP-1501.", "Check quote QUO-1801.", "Prepare the deal approval pack for OPP-1511." or "Check order form ORF-1901." The agent reads the record itself from the company's sales system.

## What the desk does not do

A decision on this desk records what a member of the sales team decided, and nothing more. It changes no field or stage, approves no discount, records no approval, signs, sends and books nothing, and writes to no customer, owner or account executive. The desk calls no change operation of the company, `record_deal_approval` included. "Accept the check" records that the sales operations manager accepts the record check. "Accept the quote" records that the deal desk manager releases the quote to the account executive in the sales system; "To the approver for the discount" records that it goes to the approver the matrix names. "Approve the deal" records the approver's approval: it is the same act as the approval step of Deal Approval Pack's workflow, and after it that workflow's own step calls `record_deal_approval`, which records the approval in the approver's name. "Decline the deal" records that nothing is recorded and the quote stays not approved. "Ready to book" records that the deal desk manager books the order in the sales system. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above: the opportunity records, the quotes, the deal approvals and the order forms, each in the order of its ids, with the id the system does not hold last in each kind. Each line has the title (the record and its account), when (the close date, the quote's date, the quote sent or the form received) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: OPP-1503 (the close date moved later 3 times in the 90 days), QUO-1804 (the approver named prepared the quote), OPP-1513 (the approver named prepared the quote) and ORF-1903 (countersigned by the deal's owner). Records disagree: OPP-1504 (the product lines and QUO-1821), QUO-1805 (the quote record and QD-1805), OPP-1514 (the quote record and QD-1814) and ORF-1904 (the scanned form and ES-7718). Rules silent: OPP-1505 (the stage "on hold"), QUO-1806 (a line at no charge), OPP-1515 (a term added to the standard terms) and ORF-1905 (a clause written by hand). The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. A row's lines read "What the records show" and "Rule". On a deal approval with a pack, the pack stands under its heading below the rows.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Mark | Shown as |
|---|---|
| met, within | Quiet: grey, a tick. A close date of today, a form signed on the valid-until date, a validity of exactly 30 days and a margin of exactly 30.0% are met; a discount of exactly 5.0% is within |
| nothing found, does not apply | Quiet: grey, a dash |
| approval needed | Amber, an exclamation mark: the approver the matrix names, a route, not a broken rule. A discount of exactly 20.0% falls to the sales director |
| not met | Red, a cross |
| control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "not met", "needing approval" and "at a control point", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Opportunity record | Accept the check | The check is accepted; the desk changes no field and no stage |
| Opportunity record | Back to the owner | The fields to complete. The case waits; what came back is added and the agent checks again |
| Quote | Accept the quote | The deal desk manager releases the quote to the account executive in the sales system |
| Quote | To the approver for the discount | The quote goes to the approver the discount matrix names; the desk approves no discount |
| Deal approval | Approve the deal | The approver approves; the workflow of Deal Approval Pack then records the approval in the approver's name, outside this desk |
| Deal approval | Decline the deal | Nothing is recorded at the company; the quote stays not approved |
| Order form | Ready to book | The deal desk manager books the order in the sales system |
| Quote, deal approval, order form | Back to the account executive | What the account executive must correct or send. The case waits; what came back is added and the agent checks again |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On an opportunity record, "the record is complete" marks "Accept the check", "back to the owner, fields to complete" marks "Back to the owner", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button, as the sales operations manager decides how a stage the table does not hold is handled and records the ruling in the note. On a quote, "the quote follows the rules" marks "Accept the quote", "discount approval needed" marks "To the approver for the discount", "back to the account executive for corrections" marks "Back to the account executive", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. On a deal approval, "a pack is drafted" marks "Approve the deal", "the quote is not ready" marks "Back to the account executive", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. On an order form, "ready to book" marks "Ready to book", "back to the account executive for corrections" marks "Back to the account executive", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-five demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| OPP-1501 | Every row met; the close date 30 Nov 2026 is today, not past; close date moves nothing found. The record is complete |
| OPP-1502 | Stage fields not met (no product line); close date 25 Nov 2026 has passed; amount USD 12,000.00 with no line to equal. Back to the owner, fields to complete |
| OPP-1503 | Close date moves control point: moved later 3 times in the 90 days, each move with its dates. A control point first |
| OPP-1504 | Amount disagree: by the lines USD 48,600.00, by QUO-1821 USD 46,200.00; neither chosen. The records disagree |
| OPP-1505 | Stage fields rules silent: the stage "on hold" is not in the stage table. The rules do not cover it |
| OPP-1599, record check | Not held: two sentences |
| QUO-1801 | Both lines met; discount USD 245.00, exactly 5.0%, within; margin 37.2%; valid exactly 30 days, met; approver does not apply. The quote follows the rules |
| QUO-1802 | Line 1 not met (USD 74.00 where the price book gives USD 78.00 from 15 Nov 2026); line 2 not met (PRD-1709 discontinued from 31 Oct 2026). Back to the account executive for corrections |
| QUO-1803 | Discount 14.1%, approval needed, the sales director; margin 32.3%; approver met. Discount approval needed |
| QUO-1804 | Discount 8.0%, the deal desk manager; approver control point: the approver named prepared the quote. A control point first |
| QUO-1805 | Line, discount, margin and approver disagree: by the record 9.8%, the deal desk manager, margin 33.5%; by QD-1805 17.2%, the sales director, margin 27.5%. The records disagree |
| QUO-1806 | Line 2 at no charge rules silent; discount 10.1% or 0.0%, margin 29.7% or 36.5%. The rules do not cover it |
| QUO-1899 | Not held: two sentences |
| OPP-1511 | QUO-1811, 20.0%, exactly the limit, the sales director; margin 31.3%; independence met; the approval pack for Saskia Brandreth. A pack is drafted |
| OPP-1512 | Quote not met: QUO-1812 is still a draft; every other row does not apply. Back to the account executive, the quote is not ready |
| OPP-1513 | QUO-1813, 8.0%, the deal desk manager; independence control point: she prepared the quote. A control point first |
| OPP-1514 | Discount, margin and approver disagree: by the record 18.0%, the sales director, 32.9%; by QD-1814 22.0%, the managing director, 29.5%. The records disagree |
| OPP-1515 | Discount exactly 5.0%, within; terms added rules silent: a most favoured customer price clause. The rules do not cover it |
| OPP-1599, deal approval | Not held: two sentences |
| ORF-1901 | Every row met; signed on 30 Nov 2026, the valid-until date of QUO-1831 itself, in time; deal approval does not apply (4.0%). Ready to book |
| ORF-1902 | Customer name not met ("Pickering Vale Construction"); signatory not met (a site manager). Back to the account executive for corrections |
| ORF-1903 | Deal approval met (DAP-1833); countersignature control point: the deal's owner countersigned. A control point first |
| ORF-1904 | Lines disagree: the scanned form USD 48,600.00, ES-7718 USD 46,200.00. The records disagree |
| ORF-1905 | Clauses added rules silent: "delivery to site in two drops at no charge". The rules do not cover it |
| ORF-1999 | Not held: two sentences |

## What the engine cannot do here

- **One decision per case** (`lib/cases.js`, `applyDecision`), so a deal whose pack names a second approver (the managing director for a margin below 30.0%, the finance controller for longer terms) is decided once on the desk. The decider names the other approver in the note. No demo case has one.
- **"Approve the deal" on the desk does not reach the workflow.** It records the approver's decision in the register; the approval step of Deal Approval Pack's workflow is answered in Work Room, and only that step's run calls `record_deal_approval`. The desk and the workflow are not joined.
- **One chip per case**, the first flag that fits, so a case whose rows hold two of control point, records disagree and rules silent shows only the first; the rows show both. No demo case has two.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: not met, control point, disagree and rules silent, and approval needed for a quote and a deal approval.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit**, so the lines and the totals of a form sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The stand-in finds a reply by a part of the case title.** The two cases of OPP-1599 are held apart by "record check" and "deal approval" in their titles, and no title names another case's id.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), the version the procurement desks use. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.arrivedVia` with a way for a case entered by hand, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings. The demo cases entered by hand carry `arrived_via: "hand"`, so their story says so.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/sales/desks/deal/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
RECORD_CHECK_AGENT_ID=<id of Record Check> \
QUOTE_CHECK_AGENT_ID=<id of Quote Check> \
DEAL_APPROVAL_AGENT_ID=<id of Deal Approval Pack> \
ORDER_FORM_AGENT_ID=<id of Order Form Check> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Opportunity record`, `Quote`, `Deal approval` or `Order form`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again. [`demo-company/tests/test_deal_desk_cases.py`](../../../demo-company/tests/test_deal_desk_cases.py) fails when they drift apart.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `OPP-1501:`, `QUO-1801:`, `OPP-1599: id given by phone, deal` or `ORF-1999:`). Each follows its agent's Output section and the right answers of the invented company's scenario list: the rows, the summary lines and the approval pack are written by the agent's own workflow code (`step.py`) from what the company returns for 30 Nov 2026, and the Saved line says that the reply comes from the stand-in and that nothing was saved. [`test_deal_desk_cases.py`](../../../demo-company/tests/test_deal_desk_cases.py) holds every reply to the workflow's own reply.

```bash
DESK_CONFIG=../katonic-agent-catalog/sales/desks/deal/desk.config.json PORT=8951 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8951`, `PORT=8950`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's sales system sends it to `POST /api/intake` with the intake token: when an opportunity changes (`opportunity-updated`), a quote is submitted for checking (`quote-submitted`), a deal approval is requested (`approval-requested`) or an order form is received (`order-form-received`). Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in agent, on the engine's `main` at commit 4510e5e, with the stand-in on port 8951 and the desk on port 8950 (four agent ids, one for each kind, the sign-in headers trusted so that two people could act, an intake token and an empty data folder), and driven through the desk's own HTTP API by a script: the settings, with each kind's instruction set against its agent's sections; the twenty-five demo cases in the order of the queue; a draft of every case, with each case's rows, sentences, rules, marks, tones and proposal set against what the invented company returns, the agent each kind called, the chip, and the button each proposal marks; the set reply of each id not held; a decision on every case (the marked button, "Settle a record first" where the rules are silent, and a removal for each id not held), with the status each records; a case entered by hand, an invalid form, four eyes (the person who entered it cannot decide it but can send it back), a send-back that drafts again with the note, a decision the kind does not offer refused by the server, a wait with the owner and what came back, the intake with a good and a bad token, and the register with its export. The run made 382 checks with no fault. A question to the agent on a case was answered by the stand-in's own canned answer.

Not done: the desk was not opened in a browser, so the page itself (the queue, the chips, the count, the pack under its heading, the themes, a phone-width window) has not been looked at by a person or a test; whether the desk called nothing but the platform's chat was not recorded; and it has not been run against real agents on a platform, or beside the workflow of Deal Approval Pack.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-five demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
