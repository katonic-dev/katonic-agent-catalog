# Requisitions and sourcing desk

The settings folder that turns the Katonic case desk into the requisitions and sourcing desk of a company's procurement team. Four kinds of case sit in one queue: the check of a purchase requisition, the comparison of the quotes of a closed request for quotation with the award notice it drafts, the check of a sole-source request, and the review of a purchase order change. Each kind goes to its own agent. A member of the procurement team, or the approver named on a requisition, decides.

Tarnwell Group (an invented company), its entities, suppliers, staff, requisitions, requests for quotation, quotes, sole-source requests and purchase orders are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Purchase requisition | [Purchase Requisition Check](../../agents/purchase-requisition-check/README.md) | The requisition as held, with its requester, approver named, supplier proposed, lines and quotes attached | One row for each line, then the budget, the quotes, the approver's limit, the approver, the split check and the supplier, by the requisition rules PU-1 to PU-9 | The approver named on the requisition |
| Request for quotation | [Quote Comparison](../../agents/quote-comparison/README.md) | The request as held, with its criteria, requirements and each quote in the order received | One row for each quote in the order received, then the required number, by the sourcing rules SO-1 to SO-9. Where the records allow an award, the award notice to the supplier | The category manager named on the request |
| Sole-source request | [Sole-Source Justification Check](../../agents/sole-source-justification-check/README.md) | The request as held, with its reason, evidence, market check and the value by each record | One row each for the reason, the evidence, the market check, the value, independence, earlier sole sources and the supplier, by the sole-source rules SS-1 to SS-9 | The category manager named on the request |
| Purchase order change | [Purchase Order Change Review](../../agents/purchase-order-change-review/README.md) | The change asked, the order as approved, changes approved before, and the receipts, delivery notes and invoices | One row for each line or date changed, then the cumulative change, re-approval, who decides, the award and the contract price, by the change rules CO-1 to CO-9 | The buyer named on the order; the approver named where re-approval is needed |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, and "Writing the award notice" for Quote Comparison, so the two stay in step. The case carries the message the agent's own tests send: "Check purchase requisition PRQ-7601.", "Compare the quotes for RFQ-7701.", "Check sole-source request SSR-7901." or "Review purchase order change request POC-8001." The agent reads the record itself from the company's procurement system.

## What the desk does not do

A decision on this desk records that a member of the procurement team, or the approver named on a requisition, accepts, sends back or sets aside the agent's draft, and nothing more. It approves no requisition, raises and changes no purchase order, awards no request, records no award, sends no award notice, invites no supplier, approves and refuses no sole-source request, and writes to no requester, buyer or supplier. The desk calls no change operation of the company, `record_award` included. "Ready to approve" records that the approver approves the requisition in the procurement system, and a buyer then sources it. "Approve the award" records the category manager's approval: it is the same act as the approval step of the workflow that wraps Quote Comparison, and after it that workflow's own step calls `record_award`, which records the award and the notice as sent in the category manager's name; the buyer raises the purchase order. "Decline the award" records that nothing is recorded and no notice goes. "Accept the justification" records that the category manager approves or refuses the request in the procurement system. "Accept the review" records that the buyer changes the order there; "To the approver for re-approval" records that the approver re-approves first. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the oldest first: the requisition submitted first, the request that closed first, the sole-source request submitted first and the change requested first; the request still open and the ids not held come last. Each line has the title (the id and what is bought, or the order and the change), when (submitted, closed, closes, requested, or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records. Control point: PRQ-7603 (the approver is the requester; a split requisition with PRQ-7613), RFQ-7703 (QTE-7810 received 40 minutes late), SSR-7904 (earlier sole sources above the limit) and POC-8004 (requested by the buyer who decides it; above the next-ranked quote). Records disagree: PRQ-7604, RFQ-7704, SSR-7905 and POC-8005. Rules silent: PRQ-7605, RFQ-7705, SSR-7906 and POC-8006. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "2 not met" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule".
- **The award notice on a card of its own** below the rows of a request whose draft holds an award: "The award notice to the supplier" (Draft. Not sent.). "Edit the text" gives it a box of its own, and an edited notice is kept as a new version in the decider's name.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Purchase requisition, sole-source request, purchase order change | met | Quiet: grey, a tick. A price equal to the catalogue or contract price, or a figure exactly on its limit, meets it |
| Purchase requisition | within | Quiet: grey, a tick. A total exactly the budget left is within |
| Purchase order change | within the threshold | Quiet: grey, a tick. Exactly 10.0% is within |
| Request for quotation | scored, highest score, recommended, reached | Quiet: grey, a tick. A quote exactly at the closing time is in time; exactly the number needed is reached |
| Every kind but a request for quotation | nothing found, does not apply | Quiet: grey, a dash |
| Purchase requisition, sole-source request, purchase order change | not met | Red, a cross: the rule is not kept |
| Purchase requisition | over | Red, a cross: above the budget left or the approver's limit |
| Request for quotation | not compliant, not reached | Red, a cross |
| Sole-source request | over the limit | Amber, an exclamation mark: the purchase goes to a request for quotation. A route, not a broken rule |
| Purchase order change | re-approval needed | Amber, an exclamation mark: the approver named re-approves first. A route, not a broken rule |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "at a control point" and "needing re-approval" for two marks, so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Purchase requisition | Ready to approve | The check is accepted; the approver approves the requisition in the procurement system and a buyer then sources it |
| Request for quotation | Approve the award | The category manager approves the award and the notice; the workflow that wraps the agent then records the award and the notice as sent, outside this desk |
| Request for quotation | Decline the award | Nothing is recorded at the company and no notice goes; the request stays closed and not awarded |
| Sole-source request | Accept the justification | The check is accepted; the category manager approves or refuses the request in the procurement system |
| Purchase order change | Accept the review | The review is accepted; the buyer changes the order in the procurement system |
| Purchase order change | To the approver for re-approval | The approver re-approves in the procurement system, then the buyer changes the order |
| Purchase requisition, sole-source request, purchase order change | Back to the requester | What the requester must correct or send. The case waits; what came back is added and the agent checks again |
| Request for quotation | Back to the buyer to invite more suppliers | What the buyer is to do. The case waits; what came back is added and the agent compares again |
| Sole-source request | To the buyer for a request for quotation | The purchase goes to a buyer for a request for quotation |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a requisition, "ready to approve" marks "Ready to approve", "back to the requester for corrections" marks "Back to the requester", "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button, as the approver decides how a charge that recurs is counted and records the ruling in the note; on a request for quotation, "an award is drafted" marks "Approve the award", "too few compliant quotes" marks "Back to the buyer to invite more suppliers", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button; on a sole-source request, "the justification is complete" marks "Accept the justification", "back to the requester for evidence" marks "Back to the requester", "to the buyer for a request for quotation" marks its own button, the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button; on an order change, "within the buyer's authority" marks "Accept the review", "re-approval needed" marks "To the approver for re-approval", "back to the requester for corrections" marks "Back to the requester", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-seven demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| PRQ-7605 | A charge by the month for 24 months: line 1, the budget, the quotes and the approver's limit rules silent; one month USD 900.00, the term USD 21,600.00; by the term USD 11,000.00 over the budget and USD 1,600.00 over the approver's limit. The rules do not cover it |
| PRQ-7602 | Line 2 not met: USD 4.50 a unit above CAT-8440, 25.0%; quotes not met: USD 8,700.00 priced by quote needs 3, 1 held. Back to the requester for corrections |
| PRQ-7603 | Two control points: the approver named is the requester (PU-6); PRQ-7603 and PRQ-7613, same cost centre and supplier, 4 days apart, together USD 9,450.00 (PU-7). A control point first |
| PRQ-7601 | Both lines at the contract price, met; the total USD 5,000.00 exactly the budget left, within, USD 0.00 after. Ready to approve |
| PRQ-7604 | Line 1 disagree: by CAT-8441 USD 0.20 a unit below the catalogue price, met; by CPL-8542 USD 0.40 a unit above the contract price, 2.9%, not met; neither chosen. The records disagree |
| PRQ-7699 | Not held: two sentences |
| RFQ-7705 | QTE-7816 rules silent, a price tied to the steel bar index; with it QTE-7816 the highest, 3 of 3 reached; without it QTE-7815 the highest, 2 of 3 not reached. The rules do not cover it |
| RFQ-7703 | QTE-7810 control point: received 40 minutes after the closing time, USD 2,500.00 below the lowest compliant quote in time, not scored; QTE-7808 highest score; 3 of 3 reached. A control point first |
| RFQ-7702 | QTE-7805 not compliant, 5 trucks quoted against 6; QTE-7806 highest score; 2 of 3, not reached. Back to the buyer, too few compliant quotes |
| RFQ-7704 | QTE-7812 disagree: USD 31,500.00 by the supplier portal entry, USD 32,700.00 by the quote document; the scores each way; 3 of 3 reached either way. The records disagree |
| RFQ-7701 | QTE-7803 Lowmoor Metals recommended, weighted 93.41; QTE-7802 received exactly at the closing time, in time; 3 of 3, exactly the number, reached. The award notice. An award is drafted |
| RFQ-7706 | Closes on 3 Dec 2026 at 12:00: the system's sentence and that nothing was compared or saved |
| RFQ-7799 | Not held: two sentences |
| SSR-7902 | Evidence not met: no maker's statement; market check not met: none recorded. Back to the requester for evidence |
| SSR-7903 | Evidence not met: PO-7124 received in full; value over the limit, USD 164,000.00, USD 64,000.00 over. To the buyer for a request for quotation |
| SSR-7906 | Reason rules silent: the customer's contract names the make, not one of the four reasons; evidence does not apply. The rules do not cover it |
| SSR-7904 | Earlier sole sources control point: SSR-7911 and SSR-7912, with this one USD 104,500.00, USD 4,500.00 above USD 100,000.00. A control point first |
| SSR-7905 | Value disagree: USD 23,500.00 by the request form, within the urgent-need limit; USD 26,320.00 by the supplier's quote, USD 1,320.00 over it. The records disagree |
| SSR-7901 | Every check met; the maker's letter 365 days old, exactly on the limit; the value exactly USD 100,000.00, within. The justification is complete |
| SSR-7999 | Not held: two sentences |
| POC-8004 | Two control points: requested by the buyer who decides it (CO-5); USD 400.00 above QTE-7832, ranked second on RFQ-7711 (CO-6); up 2.9%. A control point first |
| POC-8002 | Cumulative change re-approval needed: up USD 2,120.00, 15.1%, POC-8011 counted; the approver named holds AL-4. Re-approval needed |
| POC-8006 | Change asked rules silent: a change of entity from Tarnwell Services to Tarnwell Distribution. The rules do not cover it |
| POC-8005 | Line 1 disagree: by GR-7264 24 received, 28 is above it; by BT-DN-7731 30 delivered, 28 is 2 below it. The records disagree |
| POC-8001 | Up USD 1,200.00, 10.0%, exactly the threshold, within; the buyer decides. Within the buyer's authority |
| POC-8003 | Line 1 not met: a new price on what is received and invoiced; line 2 not met: 20 is below the 30 received. Back to the requester for corrections |
| POC-8099 | Not held: two sentences |

## What the engine cannot do here

- **The award decisions show on every request for quotation, not only on one whose saved draft holds an award** (`lib/cases.js`, `kindRules`, line 562: the decisions come from the kind alone, never from the draft), so "Approve the award" and "Decline the award" stand on RFQ-7702 to RFQ-7706 too; there the proposal marks another button or none, and the server does not refuse them.
- **The register shows the desk's own decision, not what `record_award` wrote**: the desk calls no change operation, so who approved and when is the desk's row, and the company's award record is written by the workflow's record step.
- **One chip per case**, the first flag that fits (`lib/cases.js`, `flagOf`, line 321), so a case whose rows hold two of control point, disagree and rules silent shows only the first; the rows show both.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: not met, over, control point, disagree and rules silent for a requisition; not compliant, not reached, control point, disagree and rules silent for a request for quotation; not met, over the limit, control point, disagree and rules silent for a sole-source request; not met, re-approval needed, control point, disagree and rules silent for an order change.
- **The count's words are one setting for the whole desk**, so "1 rules silent" keeps the mark's own words.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so lines, quotes, evidence and receipts sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled, corrected or sent".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the award notice, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/procurement/desks/requisitions-sourcing/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
REQUISITION_CHECK_AGENT_ID=<id of Purchase Requisition Check> \
QUOTE_COMPARISON_AGENT_ID=<id of Quote Comparison> \
SOLE_SOURCE_AGENT_ID=<id of Sole-Source Justification Check> \
PO_CHANGE_AGENT_ID=<id of Purchase Order Change Review> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Purchase requisition`, `Request for quotation`, `Sole-source request` or `Purchase order change`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `PRQ-7601:`, `RFQ-7701:`, `SSR-7904:` or `POC-8002:`). Each follows its agent's Output section and the right answers of the invented company's scenario list, and every id, date, figure and sentence of the system in it is what the company returns for 30 Nov 2026, built by a script from the company's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/procurement/desks/requisitions-sourcing/desk.config.json PORT=8752 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8752`, `PORT=8751`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's procurement system sends it to `POST /api/intake` with the intake token: when a requisition is submitted, a request for quotation closes, a sole-source request is submitted or a purchase order change is logged. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8751 and a recording proxy for the stand-in on a named pipe (8752 kept free): the shape of the canned replies and of the four instructions, set against the agents' own instructions and tests; the twenty-seven demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own measure and each case against the procurement section of the invented company's scenario list; the three chips; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the award notice; every decision on a case it fits, with a second run of RFQ-7701 sent by the procurement system through the intake and declined, three waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the scenario list (164 checks) and against the agents' own test checks (135 checks), with no fault.

The first run passed 14 of 15 scenarios (775 of 776 checks): one check of the script read the proposal of the second run before its case had opened. After the design review the settings changed: the head of a case names the records of a control point in a few words, a line's quantity reads "40 drums at USD 86.00" and a monthly charge does not repeat its term, a charge by the month shows its value for a month and for the term, and a request for quotation names its entity and category manager rather than repeating its title. The final run passed all 15 scenarios (776 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform, and against the workflow that wraps Quote Comparison.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-seven demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
