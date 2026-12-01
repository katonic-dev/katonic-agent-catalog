# Matters desk

The settings folder that turns the Katonic case desk into the matters desk of a company's in-house legal team. Four kinds of case sit in one queue: the summary of a dispute's file when a document is added to it, the privilege check of a batch of documents collected for disclosure, the review of a law firm's invoice when it arrives, and a matter's budget against its spend for a month that has ended. Each kind goes to its own agent. Disputes counsel or the matter's responsible lawyer decides.

Tarnwell Group (an invented company), its matters, law firms, invoices, documents and staff are invented. Nothing here is legal advice.

**State: written, and run against the engine's stand-in agent through the desk's own API on the engine's `main` at commit 4510e5e (466 checks, no fault). Not yet looked at in a browser, and not yet run against real agents on a platform.**

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Dispute file | [Dispute File Summary](../../agents/dispute-file-summary/README.md) | The matter as held: the company's side, the other side, the amount claimed, the forum, the responsible lawyer, the firm, each document of the file by its id, kind, date and title, and the correspondence log | The claim, the issues, each deadline the orders set with its days, the next hearing, the letters awaiting a reply and any privileged document the log shows as sent outside, by the dispute file rules DF-1 to DF-9 | Disputes counsel |
| Review batch | [Privilege Review Check](../../agents/privilege-review-check/README.md) | The batch as held: its matter, who collected it and when, and each document by its id, kind, date, title, author, recipients and mark | Each document flagged for a lawyer's privilege review with its reasons, shared outside or not flagged, and any flagged document already produced, by the privilege rules PV-1 to PV-9 | Disputes counsel |
| Law firm invoice | [Outside Counsel Invoice Review](../../agents/outside-counsel-invoice-review/README.md) | The invoice as held: the firm, the matter, the engagement and its fees estimate, the responsible lawyer, each time entry, expense and other charge, and the stated total | The rates, the daily hours, the charges not chargeable, the expenses, the fees against the cap, the stated total, any entry billed twice, any charge outside the guidelines and the amount the rules give, by the billing guidelines BG-1 to BG-9 | The matter's responsible lawyer; finance pays |
| Matter budget | [Matter Budget Report](../../agents/matter-budget-report/README.md) | The matter, the month, the responsible lawyer, the budget by phase and the engagements with their fees estimates | Each phase's spend to the month's end against its budget, the phases outside it, any firm not engaged, the matter's total and the month's spend, by the matter budget rules MB-1 to MB-9 | The matter's responsible lawyer |

Contracts and NDAs are the legal contracts desk's; requests to legal, personal data requests and IP renewals are the legal front door desk's.

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "Reading the dispute file" (or "Reading the review batch", "Reading the invoice", "Reading the matter's budget"), "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Summarise the dispute file MAT-4401.", "Check review batch PRV-4501 for privilege.", "Review outside counsel invoice OCI-4601." or "Prepare the budget report for MAT-4401 for October 2026." The agent reads the record itself from the company's legal system.

## What the desk does not do

A decision on this desk records what a named lawyer decided, and nothing more. It gives no view on a dispute, files nothing, decides no privilege, releases no document, approves and pays no invoice, changes no budget and writes to no court, firm or other side. The desk calls no change operation of the company, `record_invoice_approval` included. It never shows a document's contents: a case names each document by its id, kind, date, title, author and recipients only, which is all the company's legal system holds of it. "Accept the summary" records that disputes counsel records the next steps on the matter. "Accept the check" records that disputes counsel decides each flagged document's privilege on the batch's record; only counsel releases documents. "Approve the amount" records the responsible lawyer's approval: it is the same act as the approval step of Outside Counsel Invoice Review's workflow, and after it that workflow's own step calls `record_invoice_approval`, which records the invoice as approved for payment in the lawyer's name; finance pays. "Decline the invoice" records that nothing is recorded at the company, the invoice stays received, and the legal operations manager raises the query with the firm. "Accept the report" records that the responsible lawyer keeps the budget or asks the general counsel to change it on the matter's record. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above: the dispute files, the review batches, the law firm invoices and the matter budgets, each in the order of its ids, with the set reply and the id the system does not hold last in each kind. A dispute file and a budget of one matter are held apart by their ids: the dispute file is the matter alone (`MAT-4401`), the budget the matter and the month (`MAT-4401, October 2026`). Each line has the title (the record and the matter), when (the matter opened, the batch collected, the invoice dated or the month run) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records in a few words. Control point: MAT-4404 (a memo marked privileged logged as sent to the other side's lawyers), PRV-4503 (a flagged email already produced), OCI-4604 (an entry also billed on OCI-4620) and MAT-4404 for October 2026 (OCI-4621 from a firm with no engagement on the matter). Records disagree: MAT-4405 (the tribunal's order and its letter), PRV-4504 (the record and the header), OCI-4605 (the stated total and the entries) and MAT-4405 for October 2026 (the budget record and ENG-4705's fees estimate). Rules silent: MAT-4406 ("within a reasonable time"), PRV-4505 (a personal address), OCI-4606 (a success fee) and MAT-4406 for October 2026 (mediation). The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. A row's two lines read, by kind: "What the file shows" and "Document"; "Author, recipients and date" and "Reasons"; "What the invoice shows" and "Rule"; "Budget and spend" and "Share".
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Mark | Shown as |
|---|---|
| listed, on track, done, not flagged, within, as invoiced | Quiet: grey, a tick. Exactly 8.0 hours in a day and an expense of exactly USD 500.00 are within |
| nothing found, other side | Quiet: grey, a dash |
| due soon, awaiting reply, flagged, shared outside, near, reduced, over the rate, over the daily limit, not chargeable, needs approval | Amber, an exclamation mark: a date, a document or an amount to act on, not a broken rule. A deadline exactly 14 days ahead is due soon; a phase at exactly 100.0% is near |
| missed, over, over the cap | Red, a cross |
| control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| disagree | The brand colour, a not-equal sign: two records differ and a lawyer settles it |
| rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Dispute file | Accept the summary | Disputes counsel records the next steps on the matter; the desk files nothing |
| Review batch | Accept the check | Disputes counsel decides each flagged document's privilege on the batch's record; only counsel releases documents |
| Law firm invoice | Approve the amount | The responsible lawyer approves; the workflow of Outside Counsel Invoice Review then records the invoice as approved for payment in the lawyer's name, outside this desk; finance pays |
| Law firm invoice | Decline the invoice | Nothing is recorded at the company; the invoice stays received, and the legal operations manager raises the query with the firm |
| Matter budget | Accept the report | The responsible lawyer keeps the budget or asks the general counsel to change it on the matter's record |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On a dispute file, "the file is in order", "deadlines due soon", "a deadline missed" and "open points to answer" mark "Accept the summary", since in each disputes counsel records the next steps; the control point and the records that disagree mark "Settle a record first"; and "the rules do not cover it" marks no button, as disputes counsel decides how a direction with no date is followed and records the ruling in the note. On a review batch, "no document flagged" and "documents to review for privilege" mark "Accept the check", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. On a law firm invoice, "approve as invoiced" and "approve with reductions" mark "Approve the amount", the control point and the records that disagree mark "Settle a record first", and "above the agreed cap" and "the rules do not cover it" mark no button. On a matter budget, "within budget", "near the budget" and "over budget" mark "Accept the report", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The thirty-one demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| MAT-4401 | The reply to the defence done; the disclosure list on track, 21 days ahead; the trial on 3 Mar 2027, 93 days ahead. The file is in order |
| MAT-4402 | The witness statements due 14 Dec 2026, exactly 14 days ahead: due soon. Deadlines due soon |
| MAT-4403 | The defence missed, 3 days past; the letter of 10 Nov 2026 awaiting reply, 20 days. A deadline missed |
| MAT-4404 | A memo marked privileged logged as sent to the other side's lawyers on 2 Nov 2026: control point. A control point first |
| MAT-4405 | The hearing on 15 Feb 2027 by the order, 22 Feb 2027 by the tribunal's letter: disagree. The records disagree |
| MAT-4406 | Further information "within a reasonable time": rules silent. The rules do not cover it |
| MAT-4411 | The system's sentence: an advisory matter, which a dispute file summary does not cover |
| MAT-4499, dispute file | Not held: two sentences |
| PRV-4501 | Four documents with no lawyer and no mark. No document flagged |
| PRV-4502 | Two flagged, one shared outside with dellow-construction.example, two not flagged. Documents to review for privilege |
| PRV-4503 | A flagged email to the firm, then a control point: produced to the other side on 3 Nov 2026. A control point first |
| PRV-4504 | By the record the author is not a lawyer, by the header disputes counsel: disagree. The records disagree |
| PRV-4505 | An email to a personal address: rules silent. The rules do not cover it |
| PRV-4506 | The system's sentence: still being collected |
| PRV-4599 | Not held: two sentences |
| OCI-4601 | 8.0 hours and USD 500.00, each exactly on the limit, within; USD 8,950.00 as invoiced. Approve as invoiced |
| OCI-4602 | USD 260.00 over the rate, USD 600.00 over the daily limit, USD 500.00 training; USD 9,450.00. Approve with reductions |
| OCI-4603 | Fees to date USD 30,625.00 of USD 30,000.00, 102.1%. Above the agreed cap |
| OCI-4604 | 3.5 hours of 12 Oct 2026 also billed on OCI-4620: control point. A control point first |
| OCI-4605 | Stated USD 6,200.00, entries USD 5,800.00: disagree. The records disagree |
| OCI-4606 | A success fee of USD 5,000.00: rules silent. The rules do not cover it |
| OCI-4611 | The system's sentence: approved for payment on 15 Oct 2026 by EMP-3440 |
| OCI-4699 | Not held: two sentences |
| MAT-4401, October 2026 | Every phase within; total 22.5%. Within budget |
| MAT-4402, October 2026 | Pleadings exactly 100.0%: near, not over. Near the budget |
| MAT-4403, October 2026 | Pleadings 112.5%: over. Over budget |
| MAT-4404, October 2026 | OCI-4621 from Brindle and Coombe with no engagement on the matter: control point. A control point first |
| MAT-4405, October 2026 | Total 84.0% of the budget record, 70.0% of ENG-4705's estimate: disagree. The records disagree |
| MAT-4406, October 2026 | USD 2,400.00 on mediation: rules silent. The rules do not cover it |
| MAT-4402, November 2026 | The system's sentence: the month has not ended; the run is on 4 Dec 2026 |
| MAT-4499, October 2026 | Not held: two sentences |

## What the engine cannot do here

- **The decisions are the kind's, not the case's** (`routing.kinds[].decisions`). The area file shows "Approve the amount" and "Decline the invoice" only on an invoice whose saved draft proposes to approve; the engine shows a kind's buttons on every case of the kind. So on OCI-4603 to OCI-4606 both buttons show; neither is marked as the agent's proposal, and the decider uses "Settle a record first" or "Send back to the agent". Pressing "Approve the amount" there records a decision in the desk's register and nothing at the company: the workflow stops such an invoice at its gate, and the company refuses `record_invoice_approval` for a review that does not propose to approve.
- **"Approve the amount" on the desk does not reach the workflow.** It records the lawyer's decision in the register; the approval step of Outside Counsel Invoice Review's workflow is answered in Work Room, and only that step's run calls `record_invoice_approval`. The desk and the workflow are not joined.
- **One chip per case**, the first flag that fits, so a case whose rows hold two of control point, records disagree and rules silent shows only the first; the rows show both. No demo case has two.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: for a dispute file missed, due soon, awaiting reply, control point, disagree and rules silent; for a review batch flagged, shared outside, control point, disagree and rules silent; for a law firm invoice the four reductions, over the cap, control point, disagree and rules silent; for a matter budget near, over, control point, disagree and rules silent.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **Labels in the case's own text are at most 19 letters, with no hyphen and no digit**, so the documents of a file, the documents of a batch and the time entries of an invoice sit under headings of their own as plain lines.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held, or a set reply, still shows the buttons of its kind.** The person sends it back or removes it.
- **The stand-in finds a reply by a part of the case title.** The two cases of MAT-4499 are held apart by "dispute file" in one title and the month in the other, and a budget's title names its month after the matter's id, so the key of a dispute file (`MAT-4401:`) is not part of a budget's title (`MAT-4401, October 2026:`).

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), the version the procurement and sales desks use. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.arrivedVia` with a way for a case entered by hand, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings. The demo cases entered by hand carry `arrived_via: "hand"`, so their story says so.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/legal/desks/matters/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
DISPUTE_FILE_AGENT_ID=<id of Dispute File Summary> \
PRIVILEGE_REVIEW_AGENT_ID=<id of Privilege Review Check> \
INVOICE_REVIEW_AGENT_ID=<id of Outside Counsel Invoice Review> \
BUDGET_REPORT_AGENT_ID=<id of Matter Budget Report> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Dispute file`, `Review batch`, `Law firm invoice` or `Matter budget`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again. [`demo-company/tests/test_matters_desk_cases.py`](../../../demo-company/tests/test_matters_desk_cases.py) fails when they drift apart.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `MAT-4401:`, `PRV-4501:`, `OCI-4601:`, `MAT-4401, October 2026:` or `MAT-4499: id given by phone, dispute`). Each follows its agent's Output section and the right answers of the invented company's scenario list: the rows and the summary lines are written by the agent's own workflow code (`step.py`) from what the company returns for 30 Nov 2026, and the Saved line says that the reply comes from the stand-in and that nothing was saved. A set reply is the system's own sentence, and a case not held gets the two sentences. [`test_matters_desk_cases.py`](../../../demo-company/tests/test_matters_desk_cases.py) holds every reply to the workflow's own reply and to the system's sentences.

```bash
DESK_CONFIG=../katonic-agent-catalog/legal/desks/matters/desk.config.json PORT=8951 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8951`, `PORT=8950`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's legal system sends it to `POST /api/intake` with the intake token: when a document is added to a dispute file (`dispute-document`), a review batch is collected (`review-batch-ready`) or a law firm's invoice is received (`counsel-invoice`), and the monthly clock for each matter's budget. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in agent, on the engine's `main` at commit 4510e5e, with the stand-in on port 8976 and the desk on port 8975 (four agent ids, one for each kind, the sign-in headers trusted so that two people could act, an intake token and an empty data folder), and driven through the desk's own HTTP API by a script: the settings, with each kind's instruction set against its agent's sections; the thirty-one demo cases in the order of the queue; a draft of every case, with each case's rows, cells, marks, tones and proposal set against what the invented company returns, the agent each kind called, the chip, and the button each proposal marks; the set reply of each case the system refuses and of each id not held; a decision on every case (the marked button, "Settle a record first" where the rules are silent or the invoice is above the cap, "Decline the invoice" on OCI-4602, and a removal for each set reply and each id not held), with the status each records; a case entered by hand, an invalid form, four eyes (the person who entered it cannot decide it but can send it back), a send-back that drafts again with the note, a decision the kind does not offer refused by the server, a wait for a record to be settled on MAT-4405 and what came back, the intake with a good and a bad token, and the register with its export. The run made 466 checks with no fault.

Not done: the desk was not opened in a browser, so the page itself (the queue, the chips, the count, the themes, a phone-width window) has not been looked at by a person or a test; a question to the agent on a case was not asked; whether the desk called nothing but the platform's chat was not recorded; and it has not been run against real agents on a platform, or beside the workflow of Outside Counsel Invoice Review.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The thirty-one demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
