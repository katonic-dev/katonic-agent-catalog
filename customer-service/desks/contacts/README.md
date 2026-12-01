# Contacts desk

The settings folder that turns the Katonic case desk into the contacts desk of a company's customer service team. Four kinds of case sit in one queue: the triage of an inbound email, the triage of a new ticket, the context of a customer before an adviser speaks to them, and the note after a call. Each kind goes to its own agent. The triage lead or the adviser decides.

Tarnwell Group (an invented company), its customers, contacts, emails, tickets, calls and staff are invented.

## The four kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Inbound email | [Email Triage](../../agents/email-triage/README.md) | The email as received: sender, mailbox, time, subject, body with any card number masked, attachments | One row each for the sender, an automatic reply where there is one, the ticket reference, the team, the priority, the attachments and the card number, by the email rules EM-1 to EM-9 | The triage lead |
| New ticket | [Ticket Triage](../../agents/ticket-triage/README.md) | The ticket as opened: customer, contact or reporter, channel, subject, description, category chosen, impact, order, attachments | One row each for the category, the priority, the owner, the information, the order, a duplicate, the reporter and the first response due, by the ticket rules TR-1 to TR-9 | The triage lead |
| Customer context | [Customer Context](../../agents/customer-context/README.md) | The customer and its tier, and the contact on the line where there is one | One row for the contacts of the 90 days, each open ticket, each order, each promised update, the complaint, the contact on the line and the preferred contact, by the context rules CX-1 to CX-9 | The adviser on the contact |
| After-call note | [Call Summary](../../agents/call-summary/README.md) | The call: customer, contact, adviser, start, ticket linked, wrap-up code and the transcript as recorded | One row each for the call, the identity, each record named, the order on the ticket, each commitment, money or goods, a recording gap and a third party, by the call rules CN-1 to CN-9; then the after-call note | The adviser who took the call |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`, so the two stay in step. The case carries the message the agent's own tests send: "Triage email EML-4201.", "Triage ticket TKT-4101.", "Gather the context for CUS-607, contact CNT-2631." or "Summarise call CALL-4301." The agent reads the record itself from the company's support system. Each of the four agents is built as a workflow of fixed steps (see its `workflow/README.md`), whose reply has the same shape as the chat form's, so the desk reads either. A case names no other id of its own kind: the account of a ticket names no possible duplicate by its id, and the account of a customer names no contact but the one on the line and no second customer, so the workflow's first step finds the one id it should.

## What the desk does not do

A decision on this desk records what the triage lead or the adviser decided, and nothing more. It opens, assigns, merges, reopens and closes no ticket, answers no email and writes to no customer, shares no account detail with a caller, and records no note or follow-up on a ticket. The desk calls no change operation of the company. "Place as proposed" records that the triage lead opens the ticket, or adds the email to the ticket named, in the service desk's own tool. "Assign as proposed" records that the triage lead assigns the ticket there. "Use the context" records that the adviser has read it. "Accept the note" records that the adviser records the note and any follow-up on the ticket. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind in the set order of the area file: the id not held comes last. Each line has the title (the id and the customer, or the vendor for an email from one), when (received, opened, asked for or ended, or entered by hand) and the status.
- **A chip of its own**, one for each case, the first that fits: "Control point" in blue, "Records disagree" in the brand colour, "Rules silent" in amber. In the queue and in the head of the case, which names the records. Control point: EML-4203 (an attachment held unopened and a card number, masked), TKT-4103 (an order held for another customer), CUS-612 (a contact on the line who is not authorised) and CALL-4303 (a refund committed to with no request). Records disagree: EML-4204, TKT-4104, CUS-614 and CALL-4304. Rules silent: EML-4206, TKT-4105, CUS-619 and CALL-4305. The chip names records only and accuses no one. A closed case shows no chip.
- **The case beside the draft.** On a phone the case is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the proposal in one line. Each part of the count is a button: pressing "1 at a control point" shows only that row, and "Show all rows" brings the rest back. A row's lines read "The records show" and "Rule". An after-call note shows its note, under the heading "After-call note", after the rows.
- **A card number shows only its last four digits**, in the case and in the draft.
- **The register** afterwards: case, kind, decision, who, when, the note and the draft version.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Every kind | met, placed, proposed, within, on time, listed | Quiet: grey, a tick. A figure exactly on its limit meets it: a ticket closed exactly 14 days before joins, a tie of open tickets goes to the lower id |
| Every kind | nothing found, does not apply | Quiet: grey, a dash |
| Every kind | found, missing, due, late, open, not placed | Amber, an exclamation mark: a thing to act on, not a broken rule. A promised update due today is due, not overdue |
| Customer context, after-call note | not met, passed, overdue | Red, a cross: the rule is not kept, or a time due has passed |
| Every kind | control point | Blue, an exclamation mark: a record the rules name for a second look, in a row of its own. It says nothing about any person |
| Every kind | disagree | The brand colour, a not-equal sign: two records differ and a person settles it |
| Every kind | rules silent | Amber, a question mark: nothing is guessed |

A mark that is not a failure is never red with a cross, a mark that is not a pass is never grey with a tick, and no mark is green. The count says "at a control point", "where records disagree" and "where the rules are silent", so it reads the same for one row or several.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Inbound email | Place as proposed | The triage is accepted; the triage lead opens the ticket or adds the email to the ticket named, and decides on a reopening, in the service desk's own tool |
| Inbound email | Place elsewhere | The team the triage lead places the email with, in the note |
| Inbound email | No ticket | The email makes no ticket |
| New ticket | Assign as proposed | The triage is accepted; the triage lead assigns the ticket in the service desk's own tool |
| New ticket | Merge with the ticket named | The triage lead merges the ticket with the one named, in the service desk's own tool |
| New ticket | Back to the adviser for the missing information | What the adviser must obtain. The case waits; what came back is added and the agent triages again |
| Customer context | Use the context | The adviser has read it; the desk shares nothing |
| After-call note | Accept the note | The adviser records the note and any follow-up on the ticket in the service desk's own tool |
| Every kind | Settle a record first | The record to settle and who settles it. The case waits; what was settled is added and the agent drafts again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has. On an inbound email, "place as proposed" and "add to the ticket named" mark "Place as proposed", "the email cannot be placed" marks "Place elsewhere", "no ticket: an automatic reply" marks "No ticket", a control point and records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button, as the customer service lead rules on an email from a vendor and records the ruling in the note. On a new ticket, "assign as proposed" marks "Assign as proposed", "a possible duplicate first" marks "Merge with the ticket named", "back to the adviser for missing information" marks its own button, the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. On a customer context, "context ready" and "overdue promises and passed targets first" mark "Use the context", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. On an after-call note, "note ready to check" and "a follow-up to record first" mark "Accept the note", the control point and the records that disagree mark "Settle a record first", and "the rules do not cover it" marks no button. Every decision takes a note. The server refuses a decision the kind does not offer.

## The twenty-seven demo cases

In the order of the queue. Every figure is what the invented company returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| EML-4201 | Sender met, CNT-2601 of CUS-601; team placed, Orders and deliveries; one pdf. Place as proposed |
| EML-4202 | Ticket reference found: TKT-4131 closed on 16 Nov 2026, exactly 14 days before, within; joins and proposed for reopening; urgent (leaking). Add to the ticket named |
| EML-4203 | Sender found by the domain of CUS-609; attachments control point, statement.zip held unopened; card number control point, ending 0004, masked. A control point first |
| EML-4204 | Ticket reference disagree: TKT-4114 is CUS-605's, the sender is CUS-615's. The records disagree |
| EML-4205 | Team not placed: Returns and refunds and Installation and maintenance; priority high for a key account. The email cannot be placed |
| EML-4206 | Sender rules silent: the domain of the vendor VEN-513. The rules do not cover it |
| EML-4207 | Automatic reply found. No ticket: an automatic reply |
| EML-4299 | Not held: two sentences |
| TKT-4101 | Owner proposed EMP-3384, EMP-3384 and EMP-3385 on 6 open tickets each, the tie to the lower id; no duplicate, as the earlier ticket is resolved; first response due 1 Dec 2026 at 08:30. Assign as proposed |
| TKT-4102 | Information missing: a photo. Back to the adviser for missing information |
| TKT-4103 | Order control point: ORD-4508 is held for another customer; no detail of it is shared. A control point first |
| TKT-4104 | Category disagree: invoice and account chosen; damaged or faulty goods by the words. The records disagree |
| TKT-4105 | Reporter rules silent: a tenant, not a contact; urgent, first response due 30 Nov 2026 at 10:50. The rules do not cover it |
| TKT-4106 | Duplicate found: TKT-4117, opened 27 Nov 2026, 3 days before. A possible duplicate first |
| TKT-4199 | Not held: two sentences |
| CUS-607 | With CNT-2631: 3 contacts; two tickets within; ORD-4542 late by 3 days; a promised update due 30 Nov 2026 at 16:00, due today, not passed. Context ready |
| CUS-610 | TKT-4143 and TKT-4144 passed; ORD-4543 late by 3 days; a promised update overdue since 28 Nov 2026 at 12:00. Overdue promises and passed targets first |
| CUS-612 | With CNT-2641: contact on the line control point, not an authorised contact; no account detail is shared. A control point first |
| CUS-614 | Preferred contact disagree: CNT-2645 by the service profile, CNT-2646 by a message on TKT-4146. The records disagree |
| CUS-619 | With CNT-2650: contact on the line rules silent, held for two customers. The rules do not cover it |
| CUS-699 | Not held: two sentences |
| CALL-4301 | 6 minutes 20 seconds; identity met; the commitment met, a follow-up recorded on TKT-4118. Note ready to check |
| CALL-4302 | The commitment not met: no follow-up recorded from the call. A follow-up to record first |
| CALL-4303 | Identity not met, checked after an account detail; money or goods control point, a refund committed to with no request on ORD-4520. A control point first |
| CALL-4304 | Order on the ticket disagree: ORD-4526 by TKT-4126, ORD-4527 by the transcript. The records disagree |
| CALL-4305 | Recording gap found, 1 minute 10 seconds; third party rules silent. The rules do not cover it |
| CALL-4399 | Not held: two sentences |

## What the engine cannot do here

- **One chip per case**, the first flag that fits (`lib/cases.js`, `flagOf`), so a case whose rows hold two of control point, disagree and rules silent would show only the first; no demo case of this desk holds two.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero: found, not placed, control point, disagree and rules silent for an inbound email; missing, found, control point, disagree and rules silent for a new ticket; passed, overdue, late, due, open, control point, disagree and rules silent for a customer context; not met, found, control point, disagree and rules silent for an after-call note. The first response due of every ticket is marked due and is not counted, as every ticket has one.
- **The count's words are one setting for the whole desk**, so "found" reads the same for a sender's domain, a duplicate and a recording gap.
- **The buttons follow the order of the desk's whole list of decisions, not the kind's own list**, so the decisions are listed in the order each kind should show them.
- **The stand-in finds a canned reply by a part of the case title**, the first key it finds in the title line (`demo/fake-platform.js`, `cannedFromFile`), so each title starts with its own id and a colon.
- **The note after the table is shown as text.** The engine reads the rows from the table and the proposal from the last line; the after-call note between them is part of the draft's text, not a section of its own.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.
- **The answer box of a waiting case has one label for every kind**: "What was settled or added".

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e), the engine the procurement and sales desks name. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.rowFilter`, `draft.summaryAboveRows`, `case.flags` with three chips, `case.foldOnPhone`, `desk.documentLinkLabel`, `intake.fields[].options`, and `waitingStatuses` with the reply settings. The five-column table is read by its own header row.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/customer-service/desks/contacts/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
EMAIL_TRIAGE_AGENT_ID=<id of Email Triage> \
TICKET_TRIAGE_AGENT_ID=<id of Ticket Triage> \
CUSTOMER_CONTEXT_AGENT_ID=<id of Customer Context> \
CALL_SUMMARY_AGENT_ID=<id of Call Summary> \
KATONIC_AGENT_ID=<any of the four, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Inbound email`, `New ticket`, `Customer context` or `After-call note`. If a kind's variable is empty, drafting such a case fails and says which variable to set. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply: the instruction repeats the agent's sections word for word, so change the agent and write the instruction again.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `EML-4201:`, `TKT-4103:`, `CUS-612:` or `CALL-4303:`). Each full reply is what the agent's workflow form, its `workflow/step.py`, writes from the invented company's own read of the case and its answer to the save, on its date of 30 Nov 2026, built by a script; for an after-call note the note is the one the laptop test of the workflow forms gives as the model's part. The Saved line says that it comes from the stand-in and that nothing was saved or changed. A case not held gets the two sentences the agent gives.

```bash
DESK_CONFIG=../katonic-agent-catalog/customer-service/desks/contacts/desk.config.json PORT=8752 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8752`, `PORT=8751`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the company's support system sends it to `POST /api/intake` with the intake token: when an email arrives (`email-received`), a ticket is opened (`ticket-opened`, for the new ticket and for its customer's context) or a call ends (`call-ended`). Their events carry an id and a message, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 1 December 2026 the desk was run against the engine's stand-in, on the engine's `main` at commit 4510e5e, by a script that called the engine's own functions and then drove the desk server over HTTP, with the stand-in platform on a port of its own; 852 checks, no fault. The script is not part of this folder. [`../../../demo-company/tests/test_desk_customer_service_contacts.py`](../../../demo-company/tests/test_desk_customer_service_contacts.py) holds the settings to the workflow forms and to the company on every run of the company's tests.

- Through the engine's functions, for each of the twenty-seven demo cases: the form, the kind's agent and instruction, each instruction set against the four sections of its agent's `instructions.md` word for word, the prompt the desk sends with the case's ask, the stand-in's reply, the rows the page reads (each row's check, sentence, rule and mark set against the company's own measure for the case), each mark's tone, the summary's first line, the proposal, the one button the proposal marks (or none), the chip, and that no reply holds a stored date or a field name. The set replies give no table, no proposal and no chip.
- Over HTTP, with `SEED_DEMO=true`: the twenty-seven cases in the order of the queue; each drafted by the stand-in, with the page's rows, proposal, chip and buttons as above; decisions a kind does not offer, and a decision with no note, refused; a decision of each kind on a case it fits (place as proposed twice, place elsewhere, no ticket, assign, merge, back to the adviser, use the context twice, accept the note twice, settle a record four times, send back), with the status each gives; a closed case that takes no second decision and no new draft; a waiting case that is not drafted again until what came back is added, and is then drafted again; a send-back whose redo carries the note; four eyes on a case entered by hand; a case the stand-in has no reply for; the intake with a good token and a bad one; an invalid form; the register with who, when, the note and the draft version for each decision; and its export.

Not yet done: the desk has not been opened in a browser, so the themes, a phone-width window, the chips and marks as drawn, the row filter by a press of the count, and the after-call note under the table as the page shows it have not been looked at; a check that the desk called nothing but the platform's chat; and a run against real agents on a platform.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The twenty-seven demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
