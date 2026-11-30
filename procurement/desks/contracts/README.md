# Contracts desk

The settings folder that turns the Katonic case desk into the contracts desk of a company's procurement team. Three kinds of case sit in one queue: the renewal watch, for one contract or for every contract whose notice date falls in the next 60 days; the review of a cost centre's month of purchases made outside a purchase order, against the contracts that cover them; and the check of a draft contract against the company's standard clause library. Each kind goes to its own agent. The category manager named on each contract, or the procurement lead, decides.

Tarnwell Group (an invented company), its entities, suppliers, staff, contracts, spend lines and purchasing cards are invented.

## The three kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Renewal watch | [Contract Renewal Watch](../../agents/contract-renewal-watch/README.md) | The contract as held, with its supplier, category manager, term, renewal, notice period, yearly value, price review and the clauses of its signed text on its term; or, for the run for today, the window | One row for each contract in the order of its earliest notice date, and a control point row after its contract, by the contract rules CT-1 to CT-9 | The category manager of each contract listed |
| Off-contract month | [Off-Contract Spend Review](../../agents/off-contract-spend-review/README.md) | The cost centre, its entity, the month and each spend line by date, with how it was bought | One row for each spend line, a row for each split purchase and the cost centre's month last, by the off-contract rules OC-1 to OC-9 | The procurement lead |
| Draft contract | [Contract Clause Check](../../agents/contract-clause-check/README.md) | The draft as held: supplier, kind, entities, yearly value, term, renewal, who submitted it, the signatories and the schedules | The required clauses present, each missing clause, the liability cap, the payment terms, the renewal, the price adjustment, the clauses outside the library and the signatory, by the clause rules CS-1 to CS-9 | The procurement lead; a missing clause goes back to the category manager |

Procurement Policy Q&A is answered in chat and has no desk.

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "Reading the watch" (or "Reading the month", "Reading the draft"), "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Prepare the renewal watch for CTR-8601.", "Prepare the renewal watch for today.", "Review off-contract spend for CC-113 for October 2026." or "Check the clauses of draft contract CTR-8650." The agent reads the record itself from the company's procurement system.

## What the desk does not do

A decision on this desk records that the category manager or the procurement lead accepts, sends back or sets aside the agent's draft, and nothing more. It renews no contract, gives no notice, takes up or lets lapse no option, blocks and changes no purchasing card, changes no order, accepts and refuses no clause, signs nothing, and writes to no supplier, employee or category manager. The desk calls no change operation of the company. "Accept the watch" records that the category manager of each contract renews it, gives notice or reviews its terms in the procurement system, and gives any notice to the supplier. "Accept the review" records that the procurement lead records any follow-up with the cost centre in the procurement system. "Accept the check" records that the procurement lead accepts or refuses each deviation on the draft contract's record. "Back to the category manager" records the clauses to add; the person who decides tells the category manager. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above: the run for today first, then each contract by its earliest notice date; the off-contract months as the clock's runs of 5 Nov 2026 came in; the draft contracts, the one submitted first at the top. The set replies and the ids not held come last in each kind. Each line has the title (the contract and its supplier, the cost centre and the month, or the draft and what it covers), when (run, notice, submitted, asked or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: the run for today and CTR-8603 (spend above the yearly value of CTR-8603, 113.1%), CC-114 (a split purchase, SPL-8809, SPL-8810 and SPL-8811 on one card) and CTR-8653 (the company's signatory named submitted the draft). Records disagree: CTR-8605 (its record against CLS-8605-9), CC-125 (CTR-8607's record against CLS-8607-2) and CTR-8654 (payment terms, CLS-8654-5 against schedule 1). Rules silent: CTR-8606 (month to month), CC-126 (SPL-8818, one amount for two categories) and CTR-8655 (CLS-8655-22). The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "3 with a deviation" shows only those rows, and "Show all rows" brings the rest back. A row's lines read "Notice date and renewal" and "Spend and price review" on a renewal watch, "Supplier, category and contract" and "Amount and contract price" on an off-contract month, and "What the draft shows" and "Rule" on a draft contract.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Renewal watch | renew, nothing due | Quiet: grey, a tick. A notice date exactly 60 days ahead is in the window; 61 days ahead is nothing due |
| Off-contract month | on contract, within | Quiet: grey, a tick. A share of exactly 10.0% is within |
| Draft contract | present, within, met | Quiet: grey, a tick. A cap exactly 100.0% is within; exactly 30 days and exactly 12 months are met |
| Off-contract month, draft contract | no contract, nothing found, does not apply | Quiet: grey, a dash |
| Renewal watch | give notice, review terms | Amber, an exclamation mark: a step for the category manager, not a broken rule |
| Off-contract month | off contract, follow up | Amber, an exclamation mark: a line or a month to look at, not a broken rule |
| Draft contract | deviation | Amber, an exclamation mark: a limit of the library passed, for the procurement lead to accept or refuse |
| Draft contract | missing | Red, a cross: a required clause is not in the draft |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green. The count says "to renew", "to give notice", "to review terms", "to follow up", "with a deviation" and "at a control point", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Renewal watch | Accept the watch | The watch is accepted; the category manager of each contract renews it, gives notice or reviews its terms in the procurement system, and gives any notice to the supplier |
| Off-contract month | Accept the review | The review is accepted; the procurement lead records any follow-up with the cost centre in the procurement system |
| Draft contract | Accept the check | The check is accepted; the procurement lead accepts or refuses each deviation on the draft contract's record |
| Draft contract | Back to the category manager | The clauses to add. The case waits; what came back is added and the agent checks again |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a renewal watch, "a renewal to decide", "give notice", "review terms" and "nothing due" mark "Accept the watch", "the records disagree" marks "Settle a record first", and "the rules do not cover it" marks no button, as the category manager decides how a contract the rules do not cover is handled and records the ruling in the note. On an off-contract month, "nothing to follow up" and "off-contract spend to follow up" mark "Accept the review", "a control point first" and "the records disagree" mark "Settle a record first", and "the rules do not cover it" marks no button. On a draft contract, "the clauses follow the library" and "deviations to decide" mark "Accept the check", "required clauses missing" marks "Back to the category manager", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-three demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| Today, 30 Nov 2026 | The clock's run, the window 30 Nov 2026 to 29 Jan 2027: CTR-8606 rules silent, CTR-8605 disagree, CTR-8602 give notice, CTR-8603 review terms, then the control point row "Spend above the yearly value, CTR-8603", then CTR-8601 renew. CTR-8604 is not listed. Imelda Garrow decides CTR-8601, Fenella Wyke the other four. The rules do not cover it |
| CTR-8606 | Rules silent: continues month to month after 31 Dec 2026, none of the three renewal types; notice date 1 Dec 2026, 1 day ahead. The rules do not cover it |
| CTR-8605 | Disagree: by the contract's record notice date 31 Dec 2026, 31 days ahead, renew; by CLS-8605-9 notice date 30 Jan 2027, 61 days ahead, nothing due; neither chosen. The records disagree |
| CTR-8602 | Give notice: notice date 1 Jan 2027; the next term would end 31 Jan 2028, after the last allowed day of 31 Jan 2027. Spend USD 39,600.00, exactly 10.0% above, not a control point. Give notice |
| CTR-8603 | Review terms: price review on 1 Jan 2027, by the published road fuel index, capped at 4.0%; then a control point row, spend USD 198,000.00 against USD 175,000.00 a year, 113.1%. Review terms |
| CTR-8601 | Renew: notice date 29 Jan 2027, 40 working days before 29 Mar 2027 with Founding Day left out, exactly 60 days ahead, in the window; next term to 29 Mar 2028, exactly the last allowed day. A renewal to decide |
| CTR-8604 | Nothing due: notice date 30 Jan 2027, 61 days ahead, one day past the window. Nothing due |
| CTR-8699 | Not held: two sentences |
| CC-113, October 2026 | SPL-8803 off contract, USD 90.00 above CPL-8541's price; the month USD 8,700.00, share 10.0%, exactly the limit, within. Nothing to follow up |
| CC-115, October 2026 | SPL-8806 off contract, USD 330.00 above CPL-8552's price; the month share 30.0%, follow up. Off-contract spend to follow up |
| CC-114, October 2026 | SPL-8809, SPL-8810 and SPL-8811 on one card, 5 days from first to last, together USD 6,790.00, USD 4,290.00 above the limit: a control point row; the month share 0.0%, within. A control point first |
| CC-125, October 2026 | SPL-8815 and SPL-8816 disagree: off contract by CTR-8607's record, no contract by CLS-8607-2; the month 42.5% one way and 0.0% the other. The records disagree |
| CC-126, October 2026 | SPL-8818 rules silent: one amount of USD 4,350.00 bills van hire and fuel; the month 14.0% with it counted, 0.0% without. The rules do not cover it |
| CC-115, November 2026 | The month has not ended: the system's sentence (the run is on 4 Dec 2026) and that nothing was saved |
| CC-199, October 2026 | Not held: two sentences |
| CTR-8654 | Payment terms disagree: 21 days by CLS-8654-5, a deviation; 30 days by schedule 1, met; neither chosen. The records disagree |
| CTR-8651 | Missing: STD-20 Health and safety on site and STD-27 Exit and handover. Required clauses missing |
| CTR-8650 | Every check present, within or met: the cap exactly 100.0%, payment exactly 30 days, renewal exactly 12 months. The clauses follow the library |
| CTR-8653 | Signatory control point: Leopold Harnett (EMP-3024) is named as signatory and submitted the draft. A control point first |
| CTR-8652 | Three deviations: the cap 150.0%, USD 18,000.00 over; payment 14 days, 16 days short; renewal 24 months, 12 over. Deviations to decide |
| CTR-8655 | CLS-8655-22, publicity, rules silent: a subject the library does not hold. The rules do not cover it |
| CTR-8601, asked for a clause check | Active, not a draft: the system's sentences and that nothing was saved |
| CTR-8699 | Not held: two sentences |

## What the engine cannot do here

- **One decision per case** (`lib/cases.js`, `applyDecision`, line 933: `c.decision` holds one decision), so the run for today, which waits for two category managers, is decided once. The decider names each category manager the watch waits for in the note; the register holds one row.
- **A line that holds only a dash is still shown** (`app.js`, line 371: a source line of "-" is drawn), so the control point row of a renewal watch shows "Notice date and renewal: -", as the agent's table writes it.
- **One chip per case**, the first flag that fits (`lib/cases.js`, `flagOf`, line 321), so the run for today shows "Control point" and not its disagree and rules silent rows; the head names all three and the rows show them.
- **A kind's count shows a zero for each mark it lists** (`app.js`, `tally`, line 248), so each kind lists only the marks worth a zero: give notice, review terms, control point, disagree and rules silent for a renewal watch; off contract, follow up, control point, disagree and rules silent for an off-contract month; missing, deviation, control point, disagree and rules silent for a draft contract.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list** (`app.js`, line 796), so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit** (`app.js`, line 623), so spend lines and schedules sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held, or a set reply, still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or sent back".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.arrivedVia` with a way for a case entered by hand, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings. The demo cases entered by hand carry `arrived_via: "hand"`, so their story says so.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/procurement/desks/contracts/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
RENEWAL_WATCH_AGENT_ID=<id of Contract Renewal Watch> \
OFF_CONTRACT_AGENT_ID=<id of Off-Contract Spend Review> \
CLAUSE_CHECK_AGENT_ID=<id of Contract Clause Check> \
KATONIC_AGENT_ID=<any of the three, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Renewal watch`, `Off-contract month` or `Draft contract`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `CTR-8601:`, `Today, 30 Nov 2026:`, `CC-114, October 2026:` or `CTR-8601, asked`). Each follows its agent's Output section and the right answers of the invented company's scenario list: the rows and the summary lines are written by the agent's own workflow code from what the company returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/procurement/desks/contracts/desk.config.json PORT=8851 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8851`, `PORT=8850`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's procurement system sends it to `POST /api/intake` with the intake token: when the clock runs the renewal watch, when the clock runs the review of a cost centre's month (the fifth day of the next month), or when a draft contract is submitted for review. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 30 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 8850 and a recording proxy for the stand-in on a named pipe (8851 kept free): the shape of the canned replies and of the three instructions, set against the agents' own instructions and tests; the twenty-three demo cases in the order of the queue, with their rows, marks, proposals and the button each proposal marks, each row set against the company's own cells and each case against the contracts section of the invented company's scenario list; the three chips; which agent and which instruction each kind used; a question to the agent; a send-back with a note and an edit of the text; every decision on a case it fits, with two waits and what came back; decisions a kind does not offer, refused by the server; the register and its export; filters, the row filter and search; a case entered by hand, with an invalid form and four eyes; the themes; a phone-width window at 390 and 360; a reload; and that the desk called nothing but the platform's chat. Before the browser, a script set every canned reply against the scenario list (121 checks) and against the agents' own test checks (109 checks), with no fault.

The first run passed 12 of 15 scenarios (653 of 657 checks): three checks of the script were wrong (a set reply that names no id, the stand-in's first line in the edit box, and the count before the case entered by hand). After the design review the settings changed: a case entered by hand says so in its story, the head of a case names a control point and the records that disagree in a few words, the spend lines of a month are shorter, the queue reads "Notice 29 Jan 2027", and the count reads "to renew". The final run passed all 15 scenarios (662 checks), with no console error, page error or failed request, and left both ports free.

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder.

Not yet done: a run against real agents on a platform, and against the workflows that wrap the three agents.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the three instructions |
| `cases.json` | The twenty-three demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
