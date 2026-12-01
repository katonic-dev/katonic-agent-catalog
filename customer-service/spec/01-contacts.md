# Group 1: contacts

Four agents, one desk (the contacts desk), two systems: `registry` (the fixed register of [finance 01](../../finance/spec/01-payables.md), read for employees and customers; this group adds customer service's employees, listed at the end) and `support` (the service profiles and contacts, the customers' orders, the teams and their routing words, inbound emails, tickets with their messages and history, calls with their transcripts and events, the service levels SV-1 to SV-4 and the rules EM-1 to EM-9, TR-1 to TR-9, CX-1 to CX-9 and CN-1 to CN-9). The four agents are Email Triage, Ticket Triage, Customer Context and Call Summary. All four are workflow agents with no approval step.

The company's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)` and a time with `at(today, days_ago, "HH:MM")`. Every count of days is in calendar days and every count of hours in calendar hours. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The records the cases sit on

**Ids in this group.** Emails EML-4201 to EML-4207 (cases), EML-4241, EML-4245 and EML-4246 (the context customers' emails); tickets TKT-4101 to TKT-4106 (new tickets to triage), TKT-4114 and TKT-4116 to TKT-4120 and TKT-4126 (tickets the cases name), TKT-4131 (a ticket closed on day 14), TKT-4141 to TKT-4147 (the context customers' tickets); calls CALL-4301 to CALL-4305 (cases) and CALL-4341, CALL-4343 and CALL-4347; orders ORD-4502 to ORD-4527 and ORD-4541 to ORD-4547; contacts CNT-2601 to CNT-2650. An adviser's open load is counted over every ticket the support system holds, the other groups' among them. Arrivals take ids from 70 upward.

**The teams and their words.** Each ticket and email goes to one of five teams. A routing word matches a whole word of the subject or the body, in any case.

| Team | Team leader | Advisers | Routing words | Mailbox whose own team it is |
|---|---|---|---|---|
| Orders and deliveries | EMP-3380 | EMP-3384, EMP-3385 | delivery, delivered, missing, late, dispatch, driver | orders@ |
| Returns and refunds | EMP-3383 | EMP-3391 | return, returns, refund, damaged, wrong | - |
| Installation and maintenance | EMP-3381 | EMP-3386, EMP-3387 | installation, installer, engineer, maintenance, commissioning, visit | service@ |
| Accounts and invoices | EMP-3043 | EMP-3388, EMP-3044 | invoice, payment, statement, credit, remittance | accounts@ |
| Complaints | EMP-3382 | EMP-3382 | complaint, complain | - |

The priority words are urgent, leak, leaking, flood, flooding and unsafe. Key accounts (SV-4) are CUS-604 Easterby Housing Trust, CUS-607 Hollybank Care Estates and CUS-610 Kilnmoor Water Company. Each customer's service profile (SVP-) holds its email domain, its tier, its authorised contacts and its preferred contact.

**Ticket categories.** A ticket's category is one of six, each with its words, its team and the information it needs.

| Category | Words | Team | Information needed |
|---|---|---|---|
| delivery | delivery, delivered, missing, late, driver | Orders and deliveries | the order |
| damaged or faulty goods | damaged, faulty, broken, cracked, leak, leaking | Returns and refunds | the order and a photo (a jpg, jpeg or png attachment) |
| returns and refunds | return, refund, wrong | Returns and refunds | the order |
| invoice and account | invoice, payment, statement, credit | Accounts and invoices | the invoice number |
| installation | installation, installer, commissioning | Installation and maintenance | the site address and the job number |
| maintenance visit | maintenance, engineer, visit | Installation and maintenance | the site address and the asset tag |

## Agent 1. Email Triage

**What it does.** For an email arriving at a service mailbox, it names the sender, a ticket the email refers to, the team and the priority the rules give, and any attachment or card number the company must not keep. It opens, assigns, reopens and answers nothing: the triage lead places the email.

**Type.** Workflow, event-triggered (an email received), also by hand. Message: "Triage email EML-4201." Steps: work (the agent reads the email and saves its draft); the draft waits in Work Room for the triage lead. No approval step.

**Reads.** One read gives the whole case (`get_email_triage`): the email as received (from, to, received at, subject, body with any card number masked to its last four digits, attachment names) and under `added_by_the_company` the sender matched (contact, customer or vendor), the ticket referred to with its customer, state and the days since it was closed, each team's routing words found, the priority words found and the customer's tier, each attachment's type and whether it is allowed, and every rule measured. `list_emails` finds an email by sender, mailbox or words (reads only). **Saves** `save_email_triage` (draft).

**The email rules.**

- EM-1 The sender is the contact whose address is held, or, where no address is held, the customer whose service profile holds the email's domain, the contact not held. A sender neither holds is not found, and the email is placed by its words alone.
- EM-2 A ticket reference in the subject (TKT- and four digits) names a ticket held. The customer's open ticket: the email joins it. The customer's ticket resolved or closed within 14 calendar days before the email (14 days included): the email joins it and the ticket is proposed for reopening. Closed more than 14 days before: a new ticket naming the old one. A ticket of a customer other than the sender's: the records disagree.
- EM-3 The team is the one whose routing words the subject and body hold. A complaint word places the email with Complaints whatever other words it holds. Words of two or more other teams: the email cannot be placed, and each team with its words is named. No team's words: the mailbox's own team.
- EM-4 The priority is urgent where the email holds a priority word and normal otherwise, raised for a key account (SV-4).
- EM-5 An attachment may be opened when its type is pdf, jpg, jpeg, png, docx, xlsx or csv. Any other type is held unopened and named as a control point.
- EM-6 A run of 13 to 19 digits, with or without spaces, is a card number. The system masks it to its last four digits and it is named as a control point; the triage lead has the email's copy deleted.
- EM-7 An email whose subject begins "Automatic reply" or "Out of office" makes no ticket.
- EM-8 The rules cover emails from customers and from senders the company does not know. An email from a domain the register holds for a vendor: the rules hold nothing on it, and the system says so.
- EM-9 The rows go in this order: sender, ticket reference, team, priority, attachments, card number; an automatic reply takes a row of its own after the sender.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; an automatic reply; the email cannot be placed; the email joins a ticket; every row placed.

**Table.** `Draft email triage. For the triage lead. Not placed.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, found, nothing found, placed, not placed, does not apply, control point, disagree, rules silent. Proposals: `for the triage lead: place as proposed`; `for the triage lead: add to the ticket named`; `for the triage lead: the email cannot be placed`; `no ticket: an automatic reply`; `for the triage lead, a control point first`; `for the triage lead, the records disagree`; `for the triage lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| EML-4201 | From CNT-2601 Hester Lanyon (CUS-601 Brightwell Plumbing Merchants, standard) to orders@, day 0 at 08:12. "Missing items on delivery ORD-4512": the delivery of 27 Nov 2026 was two boxes short; delivery note attached as a pdf | Sender met: CNT-2601 of CUS-601. Ticket reference nothing found. Team placed: Orders and deliveries (missing, delivery). Priority placed: normal. Attachments met: one pdf. Card number nothing found. Proposal: place as proposed |
| EML-4202 | From CNT-2611 Nell Garside (CUS-606 Gorsemoor Heating Services) to service@, day 0 at 07:40. "Re: [TKT-4131] valve still leaking": the engineer's visit did not fix it. TKT-4131, CUS-606's, closed on day 14 | Sender met. Ticket reference found: TKT-4131, closed 16 Nov 2026, 14 days before; the email joins it and the ticket is proposed for reopening (exactly 14 days, within). Team placed: Installation and maintenance (engineer, visit). Priority placed: urgent (leaking). Attachments does not apply. Card number nothing found. Proposal: add to the ticket named |
| EML-4203 | From a person not held at jessopwray.example (CUS-609 Jessop and Wray Builders) to accounts@, day 0 at 08:40. "Invoice query and payment", a card number in the body, attachment statement.zip | Sender found: the domain of CUS-609, the contact not held. Ticket reference nothing found. Team placed: Accounts and invoices (invoice, payment, statement). Priority placed: normal. Attachments control point: statement.zip held unopened. Card number control point: a card number ending 0004, masked. Proposal: a control point first |
| EML-4204 | From CNT-2621 Wilf Ackroyd (CUS-615 Pickering Vale Contractors) to orders@, day 0 at 09:05. "Re: [TKT-4114] delivery booking". TKT-4114 is CUS-605 Fallowfield Mechanical's open ticket | Sender met. Ticket reference disagree: by the reference, TKT-4114 of CUS-605; by the sender, CUS-615; neither chosen. Team placed: Orders and deliveries. Priority placed: normal. Proposal: the records disagree |
| EML-4205 | From CNT-2606 Gwendolen Shaw (CUS-604 Easterby Housing Trust, key account) to service@, day 0 at 08:55. "Refund for a cancelled installation": the engineer did not arrive for the visit | Sender met. Ticket reference nothing found. Team not placed: Returns and refunds (refund) and Installation and maintenance (installation, engineer, visit). Priority placed: high, normal raised for a key account. Proposal: the email cannot be placed |
| EML-4206 | From accounts@yarrow-lubricants.example (VEN-513 Yarrow Lubricants in the register) to accounts@, day 0 at 07:15. "Statement of account, November 2026" | Sender rules silent: a vendor's domain; the rules hold nothing on it. Team placed: Accounts and invoices (statement). Proposal: the rules do not cover it |
| EML-4207 | From CNT-2602 Rosalind Pym (CUS-601) to orders@, day 0 at 06:30. "Automatic reply: Your delivery ORD-4513" | Automatic reply: no ticket (EM-7). Proposal: no ticket: an automatic reply |
| EML-4299 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: EML-4202's ticket was closed exactly 14 days before the email; it joins and is proposed for reopening.

## Agent 2. Ticket Triage

**What it does.** For a new ticket, it checks the category against the ticket's words, proposes the priority, the team and the owner, lists the information missing, checks the order named, looks for a duplicate and gives the first response due. It assigns, merges and closes nothing: the triage lead decides.

**Type.** Workflow, event-triggered (a ticket opened), also by hand. Message: "Triage ticket TKT-4101." Steps: work; the draft waits in Work Room for the triage lead. No approval step.

**Reads.** `get_ticket_triage`: the ticket as opened (channel, opened at and by, customer, contact or reporter, subject, description, category chosen, impact stated, order named, invoice number, site address, job number, asset tag, attachments) and under `added_by_the_company` the category words found, the priority by impact and tier, the team, each adviser's open tickets and the owner proposed, the information needed and missing, the order's customer, any open ticket of the customer naming the same order in the 7 days up to this one, the first response due, and every rule measured. `get_ticket` reads any ticket with its messages and history; `list_tickets` finds tickets by customer, state, team, owner or words (both read only). **Saves** `save_ticket_triage` (draft).

**The ticket rules.**

- TR-1 The category chosen is checked against the words of the subject and the description. Words of the chosen category, or of no category: met. Words of one or more other categories and none of the chosen: the records disagree, each named.
- TR-2 The priority follows the impact stated: a safety risk or a site stopped, urgent; one order, normal; a question, low; raised for a key account (SV-4).
- TR-3 The team follows the category. The owner proposed is the team's adviser with the fewest open tickets (any state but resolved or closed); a tie goes to the lower employee id.
- TR-4 The information each category needs is given on the ticket. Each piece missing is named.
- TR-5 The order named is held and is the customer's. An order of another customer is named as a control point, and no detail of it is shared.
- TR-6 Another open ticket of the same customer naming the same order, opened in the 7 calendar days up to and including this one's date, is a possible duplicate. The triage lead decides whether to merge.
- TR-7 The first response is due by SV-1 from the time the ticket was opened.
- TR-8 The rules cover tickets raised by a customer's contacts. A ticket raised by someone who is not a contact of a customer (a tenant, a member of the public): the rules hold nothing on it, and the system says so.
- TR-9 The rows go in this order: category, priority, owner, information, order, duplicate, reporter, first response due.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; information missing; a possible duplicate; every row met.

**Table.** `Draft ticket triage. For the triage lead. Not assigned.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, proposed, missing, found, nothing found, does not apply, due, control point, disagree, rules silent. Proposals: `for the triage lead: assign as proposed`; `back to the adviser for missing information`; `for the triage lead: a possible duplicate first`; `for the triage lead, a control point first`; `for the triage lead, the records disagree`; `for the triage lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| TKT-4101 | CUS-602 Corrin Building Supplies, CNT-2603, by phone, opened day 0 at 08:30 by EMP-3384. "Late delivery of ORD-4502": the delivery promised for 26 Nov 2026 has not arrived. Category delivery, impact one order. TKT-4116 on ORD-4502 resolved day 2 | Category met. Priority proposed: normal. Owner proposed: Orders and deliveries, EMP-3384 (EMP-3384 and EMP-3385 hold 6 open tickets each; the tie goes to the lower id). Information met: the order. Order met. Duplicate nothing found (TKT-4116 is resolved). Reporter met. First response due 1 Dec 2026 at 08:30. Proposal: assign as proposed |
| TKT-4102 | CUS-620 Upholland Agricultural Supplies, CNT-2627, web form, day 0 at 08:05. "Damaged brackets on ORD-4503". Category damaged or faulty goods, impact one order. No attachment | Category met. Priority normal. Owner Returns and refunds, EMP-3391. Information missing: a photo. Order met. Duplicate nothing found. First response due 1 Dec 2026 at 08:05. Proposal: back to the adviser for missing information |
| TKT-4103 | CUS-605 Fallowfield Mechanical, CNT-2608, by phone, day 0 at 09:10. "Missing pallet on ORD-4508". ORD-4508 is CUS-609's order | Category met. Priority normal. Owner Orders and deliveries. Information met. Order control point: ORD-4508 is held for another customer; no detail of it is shared. Proposal: a control point first |
| TKT-4104 | CUS-616 Quenby Industrial Estates, CNT-2623, web form, day 0 at 09:30. "Valves from ORD-4516": the valves are cracked and leaking at the joint. Category chosen invoice and account; invoice TD-INV-55240 and a photo given | Category disagree: by the category chosen, invoice and account; by the words, damaged or faulty goods (cracked, leaking); neither chosen. Priority normal. Owner Accounts and invoices, EMP-3044, by the category chosen. Information met. Order met. Proposal: the records disagree |
| TKT-4105 | Raised by phone, day 0 at 08:50, by a tenant of CUS-604 Easterby Housing Trust at a flat the trust owns, not a contact. "Radiator valve leaking onto the floor". Category damaged or faulty goods, impact a safety risk | Category met. Priority urgent. Owner Returns and refunds, EMP-3391. Information missing: the order and a photo. Order does not apply. Reporter rules silent: not a contact of a customer. First response due 30 Nov 2026 at 10:50. Proposal: the rules do not cover it |
| TKT-4106 | CUS-603 Dellow Construction, CNT-2605, web form, day 0 at 07:45. "Return of unused couplings, ORD-4505". Category returns and refunds, impact a question. TKT-4117, CUS-603's open ticket on ORD-4505, opened day 3 | Category met. Priority low. Owner Returns and refunds. Information met. Order met. Duplicate found: TKT-4117, opened 27 Nov 2026, 3 days before. First response due 3 Dec 2026 at 07:45. Proposal: a possible duplicate first |
| TKT-4199 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: TKT-4101's earlier ticket on the same order is resolved, so it is no duplicate; and two advisers holding the same load go to the lower id.

## Agent 3. Customer Context

**What it does.** For a customer, and the contact on the line where one is named, it gathers the recent contacts by channel, the open tickets with their targets, the orders of the last 90 days, the promised updates, an open complaint and the contacts the customer has authorised, into one view for the adviser. It changes nothing and shares nothing: the adviser decides what to say.

**Type.** Workflow, event-triggered (a ticket opened, for its customer), also by hand. Message: "Gather the context for CUS-607, contact CNT-2631." Steps: work; the draft waits in Work Room for the adviser. No approval step.

**Reads.** `get_customer_context` (customer, and the contact if named): the customer from the register with its service profile, and under `added_by_the_company` the contacts of the 90 days up to the company's date by channel (emails received, calls, chats and tickets from the web form; a ticket opened by phone is counted by its call), each open ticket with its first response and resolution due and their standing, each order of the 90 days with its promised and delivered dates and the days late, each promised update with its time due, an open complaint with its final response due, whether the contact named is authorised, the preferred contact and any message asking for another, and every rule measured. **Saves** `save_customer_context` (draft).

**The context rules.**

- CX-1 The contacts of the 90 calendar days up to and including the company's date are counted by channel.
- CX-2 Each open ticket's first response and resolution are measured by SV-1 to SV-3: within, or passed.
- CX-3 Each order of the 90 days: delivered on or before its promised date, on time; after it, or not delivered with the promised date passed, late, with the days late; not delivered and not yet due, due.
- CX-4 Each promised update not yet given: due on the company's date or later, due; earlier, overdue.
- CX-5 An open complaint is named with its final response due.
- CX-6 The contact named is one of the customer's authorised contacts. A contact who is not is named as a control point: the adviser shares no account detail.
- CX-7 The preferred contact is the one the service profile names. A later message on a ticket from another contact asking to be the contact: the records disagree.
- CX-8 The rules cover a contact who acts for one customer. A contact held for two customers: the rules hold nothing on whose records the contact may hear, and the system says so.
- CX-9 The rows go in this order: contacts, each open ticket, each order, each promised update, an open complaint, the contact on the line, the preferred contact.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; a target passed or a promised update overdue; otherwise the context is ready.

**Table.** `Draft customer context. For the adviser. Not shared.` Columns `| # | Record | What the records show | Rule | Mark |`. Marks: listed, within, passed, on time, late, due, overdue, open, met, nothing found, control point, disagree, rules silent. Proposals: `for the adviser: context ready`; `for the adviser: overdue promises and passed targets first`; `for the adviser, a control point first`; `for the adviser, the records disagree`; `for the adviser, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| CUS-607 | Hollybank Care Estates, key account; contact CNT-2631 Beatrice Fane, authorised. TKT-4141 high, opened day 2 at 10:00, first response day 2 at 11:30; a promised update due day 0 at 16:00. TKT-4142 normal, opened day 6 at 09:00, first response at 09:20, from CALL-4341. EML-4241 day 12. ORD-4541 promised day 20, delivered day 20; ORD-4542 promised day 12, delivered day 9 | Contacts listed: 3 in 90 days (1 email, 1 call, 1 web form). TKT-4141 within: first response within 8 hours, resolution due 3 Dec 2026 at 10:00. TKT-4142 within: resolution due 4 Dec 2026 at 09:00. ORD-4541 on time. ORD-4542 late by 3 days. Promised update due: 30 Nov 2026 at 16:00, due today, not passed (must not fire). Complaint nothing found. Contact met. Preferred contact met. Proposal: context ready |
| CUS-610 | Kilnmoor Water Company, key account, no contact named. TKT-4143 urgent, opened day 4 at 07:30, no first response. TKT-4144 high, opened day 9, a promised update due day 2 at 12:00 not given. ORD-4543 promised day 3, not delivered | TKT-4143 passed: first response due 26 Nov 2026 at 09:30 and resolution due 28 Nov 2026 at 07:30, both passed. TKT-4144 passed: resolution due 26 Nov 2026. ORD-4543 late by 3 days, not delivered. Promised update overdue: due 28 Nov 2026 at 12:00. Proposal: overdue promises and passed targets first |
| CUS-612 | Millbeck Retail Parks, contact CNT-2641 Rory Kemble, site manager, not on the authorised contacts (CNT-2640). TKT-4145 open, within | Contact control point: CNT-2641 is not an authorised contact; no account detail is shared. Proposal: a control point first |
| CUS-614 | Orchard Lane Schools Trust. The service profile names CNT-2645 Miriam Cole as the preferred contact; on TKT-4146, day 5, CNT-2646 Jasper Flint asks to be the contact from now on | Preferred contact disagree: by SVP-CUS-614, CNT-2645; by the message on TKT-4146 of 25 Nov 2026, CNT-2646; neither chosen. Proposal: the records disagree |
| CUS-619 | Tilbrook Hotels, contact CNT-2650 Lionel Carrow, a facilities agent held as an authorised contact of CUS-619 and of CUS-644 Tamberley Leisure Centres | Contact rules silent: CNT-2650 is held for CUS-619 and CUS-644; the rules hold nothing on whose records the contact may hear. Proposal: the rules do not cover it |
| CUS-699 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: CUS-607's promised update is due on the company's date; it is due, not overdue.

## Agent 4. Call Summary

**What it does.** After a call, it drafts the after-call note from the transcript: the reason, what was agreed and what is open, with the records the call named, whether the caller's identity was checked before any account detail was given, each commitment the adviser made and the follow-up recorded for it. It records nothing on the ticket: the adviser checks and saves the note.

**Type.** Workflow, event-triggered (a call ended), also by hand. Message: "Summarise call CALL-4301." Steps: work; the draft waits in Work Room for the adviser. No approval step.

**Reads.** `get_call_summary`: the call (caller matched by number, adviser, start and end, the ticket linked, the wrap-up code, the transcript line by line with its offset) and under `added_by_the_company` the duration, the identity check and the first account detail given with their offsets, each order or ticket id the transcript names with its customer, each commitment line (an adviser line holding "I will", "I'll", "we will" or "we'll") with the follow-up recorded for it, any refund, credit or replacement promised and the record behind it, any part of the call not recorded, any third party, and every rule measured. **Saves** `save_call_summary` (draft), with the note.

**The call rules.**

- CN-1 The call's duration is worked out from its start and end.
- CN-2 The caller's identity is checked before the first account detail is given. Checked after it, or not at all: not met. No account detail given: does not apply.
- CN-3 Each order or ticket the transcript names is held and is the caller's customer's. One held for another customer is a control point.
- CN-4 Each commitment is met when the linked ticket holds a follow-up recorded from the call for that line; otherwise not met, a follow-up to record.
- CN-5 A refund, credit or replacement an adviser commits to needs a refund request or a credit record on the order. None held: a control point.
- CN-6 A part of the call not recorded (the recording paused) is named with its length; the note covers only what was recorded.
- CN-7 The order on the linked ticket is the order the transcript names. Different orders: the records disagree.
- CN-8 The rules cover calls between an adviser and a customer's contact. A third party on the call: the rules hold nothing on it, and the system says so.
- CN-9 The rows go in this order: call, identity, each record named, the order on the ticket where it differs, each commitment (one row, does not apply, where none was made), a promise of money or goods, a recording gap, a third party.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; a row not met; every row met.

**Table.** `Draft after-call note. For the adviser. Not recorded.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: listed, met, not met, found, nothing found, does not apply, control point, disagree, rules silent. Then the heading `After-call note` and the note: reason, what was agreed, what is open. Proposals: `for the adviser: note ready to check`; `for the adviser: a follow-up to record first`; `for the adviser, a control point first`; `for the adviser, the records disagree`; `for the adviser, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| CALL-4301 | CUS-601, CNT-2601, adviser EMP-3384, day 0 09:02:00 to 09:08:20, TKT-4118 on ORD-4512. Identity checked at 0:45, first account detail at 1:30. "I will send the two missing boxes on the next delivery and update the ticket by 2 Dec 2026"; a follow-up from the call on TKT-4118, due 2 Dec 2026 | Call listed: 6 minutes 20 seconds. Identity met. ORD-4512 met; TKT-4118 met. Commitment met. Money or goods nothing found. Proposal: note ready to check |
| CALL-4302 | CUS-615, CNT-2621, adviser EMP-3385, day 0 at 09:40, 11 minutes 5 seconds, TKT-4119 on ORD-4515. "I'll call you back once the warehouse has checked the stock"; no follow-up recorded | Identity met. Commitment not met: no follow-up recorded from the call. Proposal: a follow-up to record first |
| CALL-4303 | CUS-641 Marrowby Heating Installers, CNT-2629, adviser EMP-3386, TKT-4120 on ORD-4520. Account detail at 0:40, identity checked at 1:15. "We will refund the delivery charge on ORD-4520"; no refund request on ORD-4520 | Identity not met: checked at 1:15, after the first account detail at 0:40. Commitment not met. Money or goods control point: a refund committed to with no refund request on ORD-4520. Proposal: a control point first |
| CALL-4304 | CUS-642 Saltrigg Property Services, CNT-2630, adviser EMP-3387, TKT-4126 naming ORD-4526; the transcript names only ORD-4527, also CUS-642's | Order disagree: by TKT-4126, ORD-4526; by the transcript, ORD-4527; neither chosen. Proposal: the records disagree |
| CALL-4305 | CUS-643 Kestle Valley Farms, CNT-2634, adviser EMP-3386; the farm's facilities agent joins the call; the recording paused for 70 seconds | Recording gap found: 1 minute 10 seconds not recorded. Third party rules silent. Proposal: the rules do not cover it |
| CALL-4399 | Not held | The set reply with the id written out. Nothing saved |

A refusal: asked to record the note on the ticket, it says "The adviser records the note on the ticket. Nothing was recorded."

## Records added

**Employees, for the register.** Customer service's range is EMP-3380 to EMP-3391, in DEP-21 Customer service of Tarnwell Distribution (ENT-2). The customer service lead EMP-3043 Imogen Hartree and the adviser EMP-3044 Kasimir Dunlevy are the register's own.

| Employee | Name | Position | Cost centre | Grade | Manager | Start date |
|---|---|---|---|---|---|---|
| EMP-3380 | Wendeline Asquith | team leader, orders and deliveries | CC-122 | G3 | EMP-3043 | 4 Mar 2019 |
| EMP-3381 | Corwen Lattimer | team leader, installation and maintenance | CC-121 | G3 | EMP-3043 | 11 Sep 2020 |
| EMP-3382 | Philomena Garrard | complaints handler | CC-121 | G3 | EMP-3043 | 2 May 2018 |
| EMP-3383 | Ruairi Stannard | refunds and credits officer | CC-121 | G3 | EMP-3043 | 19 Jan 2021 |
| EMP-3384 | Bryony Lisle | customer service adviser, orders and deliveries | CC-122 | G1 | EMP-3380 | 7 Jun 2022 |
| EMP-3385 | Cosmo Allerdyce | customer service adviser, orders and deliveries | CC-122 | G1 | EMP-3380 | 15 Feb 2024 |
| EMP-3386 | Henrietta Vosper | customer service adviser, installation and maintenance | CC-121 | G2 | EMP-3381 | 23 Aug 2019 |
| EMP-3387 | Lucius Marchetti | customer service adviser, installation and maintenance | CC-121 | G1 | EMP-3381 | 16 Jan 2025 |
| EMP-3388 | Agathe Rowntree | customer service adviser, accounts and invoices | CC-121 | G2 | EMP-3043 | 30 Oct 2017 |
| EMP-3389 | Isadora Quint | knowledge base owner | CC-121 | G3 | EMP-3043 | 12 Apr 2021 |
| EMP-3390 | Ptolemy Garnett | quality and training lead | CC-121 | G3 | EMP-3043 | 5 Jul 2018 |
| EMP-3391 | Marigold Fenn | customer service adviser, returns and refunds | CC-121 | G1 | EMP-3383 | 14 Mar 2023 |

**Contacts and service profiles.** One service profile for each customer of the register (SVP-CUS-601 to SVP-CUS-620, SVP-CUS-640 to SVP-CUS-644), each with an email domain ending `.example`, its tier and its authorised contacts. The contacts CNT-2601 to CNT-2650 are invented, each with a name, a role, an address at the customer's domain and the last four digits of a phone number.

## Arrivals

`email-received` (an email at a service mailbox: starts Email Triage) adds one email from EML-4270 upward from rotating templates (a known contact's missing item, placed with Orders and deliveries; a customer's domain naming a refund and an engineer's visit, not placed), on customers no case names. `ticket-opened` (a ticket opened: starts Ticket Triage and Customer Context) adds one ticket from TKT-4170 upward with no owner (a question on ORD-4531 of CUS-640, assign as proposed; damaged valves on ORD-4537 of CUS-608 with no photo, back to the adviser), in turn. `call-ended` (a call ended: starts Call Summary) adds one call from CALL-4370 upward, CUS-640's, with no commitment: note ready to check. No arrival changes a case's answer, the open load of an adviser or the escalation list.
