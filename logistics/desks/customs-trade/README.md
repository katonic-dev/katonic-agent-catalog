# Customs and trade desk

The settings folder that turns the Katonic case desk into the customs and trade desk of a port and logistics operator. Three kinds of case sit in one queue: the check of an import declaration the broker team has drafted, the review of a complete document set field by field, and the reconciliation of a month of free zone stock. Each kind goes to its own agent. An officer or a supervisor decides.

Ilvane Ports and Logistics (an invented operator), its importers, consignors, consignees, declarations, documents, containers, bonded warehouse and stock are invented.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Import declaration | [Import Declaration Check](../../agents/import-declaration-check/README.md) | The declaration as drafted | The dangerous goods in a row of their own, first, where the declaration names them; then one row for each check the system measures under CU-1 to CU-9 | The customs broker supervisor |
| Document set | [Shipment Document Discrepancy Review](../../agents/shipment-document-discrepancy-review/README.md) | The set as received | One row for each of the six fields, each container a row of its own; then each note on a transport document that is not issued; then each field the rules do not compare that two documents print differently | The documentation officer |
| Free zone stock | [Free Zone Stock Reconciliation](../../agents/free-zone-stock-reconciliation/README.md) | The month as the count calendar holds it | One row for each of the six stock lines of the bonded warehouse, a line with no movement included | The free zone compliance officer |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send, for example "Check import declaration DEC-6101.", "Review document set DOC-6201." or "Reconcile free zone stock for November 2026." The agent reads the record itself from the operator's customs system.

Customer Shipment Q&A is answered in chat and has no desk.

## What the desk does not do

A decision on this desk records that an officer or a supervisor accepts, sends back or sets aside the agent's draft, and nothing more. It files no declaration, changes no field or heading, corrects no document, fills no blank, releases nothing, adjusts no stock, approves or writes off no loss, decides no duty and writes to no one, the broker team and the shipper included. The desk calls no change operation of the operator. "Ready to file" records that the customs broker supervisor files the declaration in the customs system; "Accept the review" records that the documentation officer accepts the review; "Accept the reconciliation" records that the free zone compliance officer explains or reports the differences, and approves a loss, adjusts the stock or decides on duty in the customs system. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case to see first at the top: the oldest declaration, the oldest set, and the month last counted. Each line has the title (the id or the month and a few words), when (drafted, received, counted, count due, or entered by hand) and the status.
- **A chip of its own**, "Dangerous goods", in amber, in the queue and in the head of a declaration that names dangerous goods. The head names the goods, the class and the container. In the demo: DEC-6102.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "2 with a discrepancy" shows only those rows, and "Show all rows" brings the rest back. A row's lines carry the labels of its kind: "The records show" and "Rule"; "Values as printed" and "Rule"; "Movements and balances" and "Difference".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Import declaration | met | Quiet: grey, a tick |
| Import declaration | does not apply | Quiet: grey, a dash |
| Import declaration | worked out | Quiet: grey, an equals sign: the duty and import tax the system works out |
| Import declaration | error | Red, a cross: the declaration breaks the rule |
| Import declaration | warning | Amber, an exclamation mark: something for the supervisor to weigh, not a broken rule |
| Import declaration | disagree | The brand colour, a not-equal sign: the declaration and the issued bill give different figures and a person settles it |
| Import declaration | safety point | Blue, an exclamation mark: the dangerous goods named in a row of their own. A fact for the people who decide, not a finding; it changes no proposal |
| Document set | agree | Quiet: grey, a tick |
| Document set | discrepancy, check digit fails, blank | Red, a cross: the documents print the field differently, a printed check digit is not the one worked out, or a field is blank on one document and printed on another |
| Document set | note to the shipper | Neutral, a dot: a difference on a transport document that is not issued, or that no issued one is held. Not a discrepancy |
| Free zone stock | reconciles | Quiet: grey, a tick |
| Free zone stock | within tolerance | Quiet: grey, an almost-equal sign: at most 0.5 per cent, exactly on the tolerance included |
| Free zone stock | not supported, not proved | Red, a cross: an exit to home use names no declaration held, or a re-export holds no proof of export |
| Free zone stock | difference | Amber, an exclamation mark: a shortage or a surplus to explain. Not a finding of fault, so no cross |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count reads "in error", "to weigh", "with a discrepancy", "to note for the shipper", "with a difference", "reconciled" and "flagged for safety", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Import declaration | Ready to file | The check is accepted; the customs broker supervisor files the declaration in the customs system |
| Import declaration | Back to the broker team | What the broker team must correct or settle. The case waits; the answer is added and the agent checks again |
| Document set | Accept the review | The review is accepted; no document is corrected |
| Document set | Back to the shipper | What the shipper must correct. The case waits; the answer is added and the agent reviews again |
| Document set | Wait for the issued document | The case waits for the issued transport document; when it is held it is added and the agent reviews again |
| Free zone stock | Accept the reconciliation | The reconciliation is accepted; the free zone compliance officer explains or reports the differences in the customs system |
| Free zone stock | Settle a record first | The record to settle and who settles it. The case waits |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. The choices of this desk: on a declaration, "ready to file" marks "Ready to file", "errors to correct" and "the records disagree" mark "Back to the broker team" (the broker team settles which weight holds with the shipper), and "warnings to weigh" and "the rules are silent" mark no button, as the supervisor weighs which rate to file on or what holds for a heading the tariff does not hold; on a document set, "the set agrees" marks "Accept the review", "discrepancies to correct" marks "Back to the shipper", "wait for the issued transport document" marks "Wait for the issued document", and "a field the rules do not cover" marks no button, as the officer settles a seal number; on free zone stock, "the stock reconciles" and "differences to explain" mark "Accept the reconciliation" (the officer explains or reports the differences), and "the rules do not cover a movement" marks "Settle a record first". Every decision takes a note. The server refuses a decision the kind does not offer.

## The sixteen demo cases

In the order of the queue. Every figure is what the invented operator returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| DEC-6104 | CU-5 met exactly on the limit, 450 kg, 2.00 per cent; CU-6 warning, OC-39107 in date to 16 Oct 2026 and out of date on 27 Nov 2026, the date drafted; duty and tax at both rates, USD 1,600.00 and USD 3,360.00 at 5%, USD 3,200.00 and USD 3,520.00 at 10%. Warnings to weigh |
| DEC-6105 | Heading TH-G770 copied as printed, met; CU-7, CU-8 and CU-9 rules silent, the tariff holds no such heading. The rules are silent |
| DEC-6101 | Every rule met; CU-2 exactly on the limit, 0.50 per cent; "Republic of Ostrenia" and "Ostrenia" one country by the list; duty USD 0.00 and tax USD 5,025.00. Ready to file |
| DEC-6102 | First row, safety point: agricultural pesticides, class K3, ILVU 620189 9; CU-1 error, terms of sale blank and not filled; CU-2 error, 6.17 per cent; CU-4 error, 30,000 litres against 28,500; CU-7 error, no import permit. Errors to correct |
| DEC-6103 | CU-3 warning, no heading declared and none named; CU-5 disagree, 18,200 kg against the issued bill's 19,300 kg, 6.04 per cent, the draft bill not compared; CU-7 and CU-8 warnings. The records disagree |
| DEC-6199 | Not held: two sentences |
| DOC-6201 | Every field agrees; the bill 150 kg over, 1.53 per cent, within the tolerance. The set agrees |
| DOC-6202 | Marks and numbers blank on the invoice; ILVU 620123 check digit 5 fails, the system works out 0; package count 556 against 560 and the description, discrepancies; the bill's weight 2.00 per cent, agree on the limit. Discrepancies to correct |
| DOC-6204 | The six fields agree; the seal on ILVU 620156 4, "SL 448120" and "SL 448210", rules silent; the superseded draft's "Sorrel Quay Hardwear" a note. A field the rules do not cover |
| DOC-6203 | The invoice and the packing list agree; no issued transport document held, a note; the draft bill's 8,300 kg, 5.06 per cent over, a note. Wait for the issued transport document |
| DOC-6299 | Not held: two sentences |
| November 2026 | L03 not proved, FZM-6306 has no proof of export; L04 within tolerance, 5 short, 0.50 per cent; L05 difference, 18 short, 2.14 per cent, the loss FZM-6309 not approved and named; L02's approved loss taken out; L01 and L06 reconcile. Differences to explain |
| October 2026 | Six lines reconcile. The stock reconciles |
| September 2026 | L02 rules silent, the repack FZM-6321, the difference cannot be told; five lines reconcile. The rules do not cover a movement |
| December 2026 | The count is due on 24 Dec 2026 and not taken: the system's two sentences and that nothing was reconciled or saved |
| FZM-6399 | Not held: two sentences |

## What the engine cannot do here

- **A container number breaks across lines in the agent's rows.** The engine keeps a record id, a date and an amount whole, but not a container number of four capitals, six digits and a check digit (`app.js`, `withIds`, line 187). In the case's own text, the head and the form's hints the desk writes container numbers with no-break spaces, so there they stay whole; the agent's text is read as written.
- **A rule cell that holds a dash shows the dash.** The agents write "-" in the Rule cell of the dangerous goods row and of a field the rules do not compare, as their Output section asks; the row then shows "Rule -" (`app.js`, `GapRows`, line 340).
- **Three decisions leave the third button on a line of its own.** The buttons sit in a grid of at least 200 px a column (`desk.css`, line 479), so on a document set "Wait for the issued document" stands alone under the other two.
- **Labels in the case's own text are at most 19 letters, with no hyphen or digit** (`app.js`, line 623), so the case text says "Bill of lading" and "Declared value", and the stock lines stand under a heading of their own.
- **The search reads only the first 2,000 characters of a case's fields** (`app.js`, line 1394).
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: error, warning, disagree and rules silent for a declaration; discrepancy, check digit fails, blank and rules silent for a document set; not supported, not proved, difference and rules silent for free zone stock.
- **The count's words are one setting for the whole desk**, so "1 rules silent", "1 blank" and "1 check digit fails" keep the mark's own words.
- **A case not held, or a month whose count is not taken, still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was sent or settled".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/logistics/desks/customs-trade/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
IMPORT_DECLARATION_AGENT_ID=<id of Import Declaration Check> \
DOCUMENT_REVIEW_AGENT_ID=<id of Shipment Document Discrepancy Review> \
STOCK_RECONCILIATION_AGENT_ID=<id of Free Zone Stock Reconciliation> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Import declaration`, `Document set` or `Free zone stock`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again. The desk's instruction adds one line: the second cell of each row starts with a capital letter, for example "Customs value" or "Container ILVU 620123 0".

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `DEC-6101:`, `DOC-6202:`, `November 2026:` or `FZM-6399:`). Each follows its agent's Output section and the right answers of the invented operator's scenario list, and every id, date, figure and sentence of the system in it is what the operator returns for 30 Nov 2026, built by a script from the operator's own replies. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/logistics/desks/customs-trade/desk.config.json PORT=8682 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8682`, `PORT=8681`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the operator's customs system sends it to `POST /api/intake` with the intake token: when the broker team drafts a declaration, when a document set is complete, and when a month's count is taken. Their events carry an id or a month, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8681 and a recording proxy for the stand-in on 8682: the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the sixteen demo cases in the order of the queue, with their rows, marks, the tone of each mark, proposals and the button each proposal marks, each row set against the operator's own measure and each case against the customs section of the invented operator's scenario list; the Dangerous goods chip and the safety point row; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with the four waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Apart from the browser, each canned reply was set against the right answers of the scenario list (proposal, the mark of every rule or line, and every quoted sentence, amount, percentage, weight, date, container and id) and against the text checks of the agents' own tests.

The first run passed 11 of 15 scenarios (412 of 416 checks; a script fault stopped it before the last scenario): the note mark's icon was a letter and read as part of its label, on two cases, and two faults were the script's own (an edited text that starts with the stand-in's line, and a phone check on a case already closed and hidden by the Open filter). Before and after the design review the settings changed: the note mark has a dot, the count says "reconciled", "in error", "to weigh", "with a discrepancy", "with a difference" and "to note for the shipper", the free zone case text lists each stock line on a line of its own with its movements, the case text says "Bill of lading" so the label stays on one line, and the form's examples keep their ids and container number whole on a phone. The final run passed all 15 scenarios (446 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform; container numbers kept whole in the agent's own text, which waits on the engine (see above).

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The sixteen demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
