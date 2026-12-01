# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The procurement desks of the same company are the model. A decision on a desk records what a member of the customer service team decided; it sends, refunds, credits, assigns, merges, reopens, closes, escalates and publishes nothing. No desk calls a change operation of the company. The one change in the pack, `send_complaint_response`, is called by Complaint Response Drafting's workflow after the complaints handler approves at its approval step, never by the desk.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message ("Triage email EML-4201.", "Check refund request RFD-4601.", and so on, as the area files give them).
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick; no mark is green. A control point shows a chip of its own, names the records, and accuses no one. A card number shows only its last four digits; so does a bank account.
- Four eyes: the person who entered a case cannot decide it. The adviser a conversation review is about never sees it on the desk, and no desk screen names an adviser in a review.
- A register of every decision: case, kind, decision, who, when, the note and the draft version.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and the id the system does not hold. A set reply (a month or a week not yet ended) is a case of its own, so the person sees the two sentences and nothing saved.
- Three decisions are shared by most kinds. "Settle a record first": two records disagree, or a control point is named, and the person settles it before deciding. "Send back": the draft goes back with the person's note, and nothing else changes. "The rules do not cover it" is decided by the customer service lead, who records the ruling in the note.

## What the engine allows

As for the procurement desks: one chip per case (control point, records disagree, rules silent, the first that fits); exactly three middle cells, the first a name that is never a dash ("Check", "Record", "Ticket or check", "Step", "Topic", "Theme"); a mark carries no date; each kind lists only the marks worth a zero; the buttons follow the desk's whole list of decisions; `cases.json` is written last to first; a case not held still shows its kind's buttons.

## Contacts desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Inbound email | Email Triage | The triage lead | Place as proposed (recorded: the triage lead opens the ticket or adds the email to the ticket named in the service desk's own tool); place elsewhere, with the team in the note; no ticket; settle a record first; send back |
| New ticket | Ticket Triage | The triage lead | Assign as proposed (recorded: the lead assigns the ticket in the service desk's own tool); merge with the ticket named; back to the adviser for the missing information; settle a record first; send back |
| Customer context | Customer Context | The adviser on the contact | Use the context (recorded: the adviser has read it; nothing is shared by the desk); settle a record first; send back |
| After-call note | Call Summary | The adviser who took the call | Accept the note (recorded: the adviser records the note and any follow-up on the ticket); settle a record first; send back |

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Inbound email | EML-4201 place as proposed; EML-4202 add to the ticket named (closed exactly 14 days before); EML-4203 a control point first (an attachment held unopened, a card number masked); EML-4204 the records disagree (a ticket reference of another customer); EML-4205 cannot be placed (two teams); EML-4206 the rules do not cover it (a vendor's domain); EML-4207 no ticket (an automatic reply); EML-4299 not held |
| New ticket | TKT-4101 assign as proposed (a tie of open tickets goes to the lower id); TKT-4102 back to the adviser (no photo); TKT-4103 a control point first (another customer's order); TKT-4104 the records disagree (category against words); TKT-4105 the rules do not cover it (a tenant, not a contact); TKT-4106 a possible duplicate; TKT-4199 not held |
| Customer context | CUS-607 context ready (a promised update due today); CUS-610 overdue promises and passed targets first; CUS-612 a control point first (a caller not authorised); CUS-614 the records disagree (preferred contact); CUS-619 the rules do not cover it (a contact of two customers); CUS-699 not held |
| After-call note | CALL-4301 note ready; CALL-4302 a follow-up to record; CALL-4303 a control point first (a refund committed to with no request); CALL-4304 the records disagree (ticket against transcript); CALL-4305 the rules do not cover it (a third party); CALL-4399 not held |

**Marks.** Quiet, grey with a tick: met, placed, proposed, within, on time, listed. Quiet, grey with a dash: nothing found, does not apply. Amber with an exclamation mark: found, missing, due, late, open, not placed (each a thing to act on, not a broken rule). Red with a cross: not met, passed, overdue. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Resolutions desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Reply | Reply Drafting | The adviser who owns the ticket | Use the draft (recorded: the adviser edits and sends the reply from the service desk's own tool); a decision first, with whom in the note; settle a record first; send back |
| Escalation | Escalation Preparation | The customer service lead | Escalate (recorded: the lead escalates each ticket named and records the owner and the next step); nothing to escalate; settle a record first; send back |
| Complaint | Complaint Response Drafting | The complaints handler; the customer service lead where the remedy is above the handler's limit | Approve the response (recorded: the handler approves at the workflow's approval step, then `send_complaint_response` records the response as sent in the handler's name); decline (recorded: nothing is sent and the run ends); settle a record first; send back |
| Refund request | Refund Eligibility Check | The refunds and credits officer; the customer service lead or the managing director above the officer's limit | Accept the check (recorded: the person named approves or refuses the refund in the finance system); back to the adviser; settle a record first; send back |

The approval decisions show only on a complaint whose saved draft holds a response and a proposal ready to approve; on any other complaint the decisions are the last two. "Approve the response" on the desk is the same act as the approval step in Work Room, and the register shows who approved and when as `send_complaint_response` wrote it.

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Reply | TKT-4121 reply ready (an article reviewed exactly 365 days before); TKT-4122 a decision first (a refund pending); TKT-4123 a control point first (a writer not authorised); TKT-4124 the records disagree (delivery note against proof of delivery); TKT-4125 the rules do not cover it (compensation for lost business); TKT-4199 not held |
| Escalation | TKT-4151 escalate; TKT-4152 nothing to escalate (exactly 10 days); TKT-4153 escalate (a key account's complaint); TKT-4154 the records disagree (two promised dates); TKT-4155 the rules do not cover it (time waiting on the customer); TKT-4156 a control point first (a priority lowered by its owner); the clock's list for 30 Nov 2026; TKT-4199 not held |
| Complaint | CMP-4701 ready to approve (a goodwill credit exactly the handler's limit); CMP-4702 overdue; CMP-4703 above the handler's limit; CMP-4704 a control point first (the handler is the person complained about); CMP-4705 the records disagree (acknowledgement); CMP-4706 the rules do not cover it (a subcontractor's driver); CMP-4799 not held |
| Refund request | RFD-4601 eligible as asked (exactly 30 days); RFD-4602 not eligible (made to order); RFD-4603 above the officer's limit; RFD-4604 a control point first (another account); RFD-4605 the records disagree (delivery note against proof of delivery); RFD-4606 the rules do not cover it (a refund in another currency); RFD-4607 not eligible (out of warranty); RFD-4699 not held |

**Marks.** Quiet, grey with a tick: met, within, found, current, listed. Quiet, grey with a dash: nothing found, does not apply. Amber with an exclamation mark: pending, open, escalate, above the limit, not current. Red with a cross: not met, passed. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Quality and knowledge desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Conversation review | Conversation Review | The quality and training lead | Accept the review (recorded: the lead notes the gaps for training by step and topic; no adviser is named); settle a record first; send back |
| Knowledge gaps | Knowledge Gap | The knowledge base owner | Accept the list (recorded: the owner plans the articles to write or review); settle a record first; send back |
| Feedback themes | Feedback Theme | The customer service lead | Accept the themes (recorded: the lead shares them with the team); pass the comment to the complaints handler; settle a record first; send back |

Self-Service Answer is answered in chat and has no desk.

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Conversation review | CHT-4401 no gap found; CHT-4402 process gaps to note; CHT-4403 a control point first (a refund promised with no request); CHT-4404 the records disagree (wrap-up against ticket); CHT-4405 the rules do not cover it (asked not to be kept); CALL-4311 no gap (a hold of exactly 180 seconds); CALL-4312 process gaps (a hold of 260 seconds); the week of 23 Nov 2026; the week of 30 Nov 2026, the set reply; CHT-4499 not held |
| Knowledge gaps | October 2026 gaps to write (a topic asked exactly 3 times); September 2026 the records disagree (30 days against 28); August 2026 the rules do not cover it (contacts coded Other); November 2026 the set reply |
| Feedback themes | October 2026 themes ready (a theme of exactly 5 comments); September 2026 a comment for the complaints handler; August 2026 the rules do not cover it (a comment not in English); November 2026 the set reply |

**Marks.** Quiet, grey with a tick: met, no gap, reported, listed. Quiet, grey with a dash: does not apply, below the threshold. Amber with an exclamation mark: gaps found, gap, review due, draft held, moved, for complaints. Red with a cross: not met. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.
