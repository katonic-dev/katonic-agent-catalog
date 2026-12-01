# Group 2: resolutions

Four agents, one desk (the resolutions desk), two systems: `registry` (employees, customers and vendors) and `support` (tickets with their messages, history and promised updates, the customers' orders with their delivery notes, proofs of delivery, invoices and payments, the help centre articles with their review dates, refund requests, complaints, and the rules RD-1 to RD-9, ES-1 to ES-9, CM-1 to CM-9 and RF-1 to RF-9 with the service levels SV-1 to SV-4). The four agents are Reply Drafting, Escalation Preparation, Complaint Response Drafting and Refund Eligibility Check. All four are workflow agents. Complaint Response Drafting holds the pack's one approval: the complaints handler approves the final response before `send_complaint_response` records it as sent.

The company's date is 30 Nov 2026, a Monday; "day 3" is three days before it. Every count of days is in calendar days and every count of hours in calendar hours. Amounts are in USD to the cent, except RFD-4606, paid in OSM. Every percentage is to one decimal, rounded half up. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The records the cases sit on

**Ids in this group.** Tickets TKT-4121 to TKT-4125 (replies to draft), TKT-4151 to TKT-4157 (escalation), TKT-4161, TKT-4162 and TKT-4164 to TKT-4166 (the complaints' tickets; CMP-4703 is on TKT-4153); calls CALL-4354, CALL-4361, CALL-4364; orders ORD-4511, ORD-4521, ORD-4524, ORD-4525, ORD-4531 to ORD-4537, ORD-4561, ORD-4562 and ORD-4566; refund requests RFD-4601 to RFD-4607 (cases) and RFD-4611 (plain, pending, USD 377.40 asked); complaints CMP-4701 to CMP-4706. Arrivals take ids from 70 upward.

**An order as the service desk holds it.** Each order (ORD-) names its customer, its entity, its lines (item, category, quantity, unit price, made to order or not), the date promised, the delivery note with its date and the quantities it gives, the proof of delivery signed by the customer with its date and quantities, the invoice number and total, and the payment with its date, amount, currency and the last four digits of the account it came from. The item categories and their warranties are fittings 24 months, valves 12 months, brackets and supports 24 months and installation workmanship 12 months.

**The help centre articles** a reply may cite are the published articles covering the ticket's topic (TP-), each with the date it was last reviewed. The articles themselves are in [03](03-quality-and-knowledge.md).

## Agent 5. Reply Drafting

**What it does.** For a ticket waiting on the service team, it drafts the reply to the customer's latest message from the ticket, the order, the earlier promises and the help articles that are current, with each source named. It sends nothing: the adviser who owns the ticket edits and sends it.

**Type.** Workflow, event-triggered (a customer message on a ticket), also by hand. Message: "Draft a reply for TKT-4121." Steps: work; the draft waits in Work Room for the adviser. No approval step: the adviser sends the reply from the service desk's own tool.

**Reads.** `get_reply_context`: the ticket with its messages and history, and under `added_by_the_company` the reply due, whether the latest message's writer is an authorised contact, the order's lines with the quantity ordered, delivered and short and its dates, the delivery note's and the proof of delivery's quantities, each article covering the ticket's topic with its review date and the days since, any refund or credit record of the order with its state, each promised update not yet given, the words of the latest message the rules hold nothing on, and every rule measured. **Saves** `save_reply_draft` (draft), with the reply.

**The reply rules.**

- RD-1 The reply is due by SV-1, at the ticket's priority, from the customer's latest message; SV-3 decides within or passed.
- RD-2 The order the ticket names is read line by line: ordered, delivered and short, with the date promised, the date delivered and the date promised for any balance.
- RD-3 A help article may be cited when it is published and was reviewed within the 365 calendar days up to and including the company's date (365 days included). Otherwise it is not current and is not cited.
- RD-4 A refund, credit or replacement may be stated in a reply only when its record is approved. A pending record: the reply says it is with the refunds and credits officer and gives no amount.
- RD-5 Each promised update on the ticket not yet given is open, and the reply speaks to it.
- RD-6 The writer of the latest message is an authorised contact of the customer. A writer who is not is named as a control point, and the reply gives no account detail.
- RD-7 The delivery note and the proof of delivery give the same quantity for each line. Different quantities: the records disagree.
- RD-8 The rules hold nothing on a request for compensation, for lost business or for a penalty. A latest message holding compensation, lost business, loss of business or penalty: the rules are silent, and the system says so.
- RD-9 The rows go in this order: reply due, writer, order, delivery records, each article, refund or credit, each open promise, what is asked.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; a pending refund or credit, or an open promise; otherwise the reply is ready.

**Table.** `Draft reply. For the adviser. Not sent.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: within, passed, met, found, current, not current, pending, open, nothing found, does not apply, control point, disagree, rules silent. Then the heading `Reply` and the reply, citing each current article by its id. Proposals: `for the adviser: reply ready to check and send`; `for the adviser: a decision is needed before the reply`; `for the adviser, a control point first`; `for the adviser, the records disagree`; `for the adviser, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| TKT-4121 | CUS-608 Inchbrook Shipyard Services, CNT-2613, normal, topic part deliveries (TP-2). Latest message day 0 at 07:55: when will the rest of ORD-4521 arrive? ORD-4521: 200 couplings 28 mm, 200 delivered; 50 isolation valves 22 mm, 40 delivered, the 10 promised for 2 Dec 2026. KB-6 reviewed day 365 | Reply due within: 1 Dec 2026 at 07:55. Writer met. Order found: line 2 short by 10, promised 2 Dec 2026. Delivery records met. KB-6 current: reviewed 30 Nov 2025, 365 days (must not fire). Refund or credit nothing found. Proposal: reply ready to check and send |
| TKT-4122 | CUS-611 Lowther Fire Systems, CNT-2617, topic returns for a change of mind (TP-7). Latest message day 1 at 16:20: has the refund for the returned valves been approved? RFD-4611 on ORD-4511 pending, USD 377.40 asked. KB-12 reviewed day 60, KB-27 reviewed day 400 | Reply due within: 30 Nov 2026 at 16:20, due today. KB-12 current. KB-27 not current: reviewed 400 days ago, not cited. Refund pending: RFD-4611 is with the refunds and credits officer; no amount is given. Proposal: a decision is needed before the reply |
| TKT-4123 | CUS-613 Nantwell Engineering. Latest message day 0 at 08:20 from CNT-2619 Pieter Brandt, not an authorised contact, asking for the account balance | Writer control point: CNT-2619 is not an authorised contact; the reply gives no account detail. Proposal: a control point first |
| TKT-4124 | CUS-617 Redwick Marine, CNT-2624. ORD-4524, 60 brass gate valves 54 mm. Delivery note DN-66524: 60 delivered. Proof of delivery signed day 4: 54 received. Latest message: 54 arrived, please send the other 6 | Delivery records disagree: by DN-66524, 60; by the proof of delivery, 54; neither chosen. Proposal: the records disagree |
| TKT-4125 | CUS-618 Stavely Rail Depots, CNT-2625. ORD-4525 delivered 2 days after its promised date. A promised update due day 1 at 12:00 not given. Latest message day 0 at 08:45 asks for compensation for the lost business | Open promise: due 29 Nov 2026 at 12:00, not given. What is asked rules silent: compensation, lost business; the rules hold nothing on it. Proposal: the rules do not cover it |
| TKT-4199 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: KB-6 was reviewed exactly 365 days before the company's date; it is current.

## Agent 6. Escalation Preparation

**What it does.** Each morning it lists the open tickets that meet an escalation rule (age, repeat contact, a target passed, a promise overdue, a key account's complaint, words of legal action, reopening) with the records behind each, for the customer service lead; or checks one ticket. It escalates, reassigns and changes nothing: the customer service lead decides.

**Type.** Workflow, scheduled (each day at 08:00: "Prepare the escalation list for today."), also by hand for one ticket. Message: "Check TKT-4151 for escalation." Steps: work; the draft waits in Work Room for the customer service lead. No approval step.

**Reads.** `get_escalation_check` (a ticket id, or today, a hyphen or nothing for the day's list): for one ticket, its age, the customer's messages and calls in the 7 days, its targets at its priority, its promised updates, a key account's open complaint, the words found, its reopenings and its priority changes, and every rule measured; for the day, every open ticket that meets a rule, one row each, with the rules it meets. **Saves** `save_escalation_check` (draft), kept as ESC-<ticket> or ESC-<date>.

**The escalation rules.**

- ES-1 An open ticket opened more than 10 calendar days before the company's date is escalated. A ticket exactly 10 days old is not.
- ES-2 Three or more messages or calls from the customer on the ticket in the 7 calendar days up to and including the company's date (3 included).
- ES-3 A first response or resolution target passed (SV-1 to SV-3), at the ticket's priority as it stands.
- ES-4 A promised update overdue.
- ES-5 A key account's ticket with an open complaint.
- ES-6 A customer's message on the ticket naming legal action, a solicitor or the Trade Disputes Service.
- ES-7 A ticket reopened twice or more.
- ES-8 A priority lowered by the ticket's own owner after the target of the higher priority had passed is named as a control point.
- ES-9 The rules hold nothing on whether the time a ticket waited on the customer counts in its age; the system gives the age both ways. Two records giving different times for the same promised update: the records disagree.

**Table.** `Draft escalation list. For the customer service lead. Not escalated.` Columns `| # | Ticket or check | What the records show | Rule | Mark |`. Marks: escalate, nothing found, listed, control point, disagree, rules silent. For the day's list the first row is "Open tickets checked" (listed) and each ticket meeting a rule takes one row with every rule it meets. Proposals: `for the customer service lead: escalate`; `nothing to escalate`; `for the customer service lead, a control point first`; `for the customer service lead, the records disagree`; `for the customer service lead, the rules do not cover it`. The proposal follows the first that applies: a rule is silent; two records disagree; a control point; a rule met; nothing.

| Case | What is in the records | Right answer in short |
|---|---|---|
| TKT-4151 | CUS-615, normal, opened day 11 at 10:00, first response the same day; one customer message in the 7 days | Age escalate: 11 days. Resolution escalate: due 29 Nov 2026 at 10:00, passed. Proposal: escalate |
| TKT-4152 | CUS-620, normal, opened day 10 at 09:00, first response the same day; two customer messages in the 7 days | Age nothing found: exactly 10 days (must not fire). Repeat contact nothing found: 2. Resolution due 30 Nov 2026 at 09:00, due today, not passed. Proposal: nothing to escalate |
| TKT-4153 | CUS-604 Easterby Housing Trust, key account, high, opened day 9; open complaint CMP-4703; three customer messages in the 7 days, one naming the Trade Disputes Service | Repeat contact escalate: 3 (exactly 3 counts). Resolution escalate: due 26 Nov 2026, passed. Complaint escalate: CMP-4703 open on a key account. Words escalate: Trade Disputes Service. Proposal: escalate |
| TKT-4154 | CUS-616, normal, opened day 6. A promised update on the ticket due day 3 at 12:00; CALL-4354, day 4, promised a call back on 1 Dec 2026 | Promised update disagree: by TKT-4154, 27 Nov 2026 at 12:00, overdue; by CALL-4354, 1 Dec 2026, not due; neither chosen. Proposal: the records disagree |
| TKT-4155 | CUS-640, low, opened day 14, waiting on the customer from day 9 to day 0 | Age rules silent: 14 days counted in full; 5 days without the 9 days waiting on the customer; the rules hold nothing on which counts. Proposal: the rules do not cover it |
| TKT-4156 | CUS-641, opened day 5 at 09:00 as high (first response due 25 Nov 2026 at 17:00). Its owner EMP-3385 lowered it to normal on day 4 at 08:00; first response day 4 at 08:30 | Priority control point: lowered from high to normal by the ticket's owner after the high target passed; the row names the records and no motive. First response within at normal. Proposal: a control point first |
| 30 Nov 2026 | The day's list | Open tickets checked: 39. One row for each open ticket meeting a rule, in id order: TKT-4125 (promise overdue), TKT-4143 (targets passed), TKT-4144 (target passed, promise overdue), TKT-4151, TKT-4153, TKT-4154 (disagree), TKT-4155 (rules silent), TKT-4156 (control point), TKT-4157 (reopened twice) and TKT-4162 (25 days old, targets passed). Proposal: the rules do not cover it |
| TKT-4199 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: TKT-4152 is exactly 10 days old and its resolution is due on the company's date; it is not escalated.

## Agent 7. Complaint Response Drafting

**What it does.** For a complaint, it sets out the timeline of every contact, checks the complaint procedure (the acknowledgement, the final response due), names the records behind each point raised, checks the remedy asked against the handler's authority, and drafts the final response. It sends nothing until the complaints handler approves; then `send_complaint_response` records the response as sent in the handler's name.

**Type.** Workflow, event-triggered (a complaint ready for its response), also by hand, with an approval. Message: "Draft the response to complaint CMP-4701." Steps: work (the agent reads the complaint and saves its draft with the response); approval (the complaints handler, or the customer service lead where the remedy is above the handler's limit, approves or declines); on approval, `send_complaint_response` with the approver's name. The handler declines: nothing is sent and the run ends.

**Reads.** `get_complaint_response`: the complaint (customer, contact, the ticket, received at, the handler, the points raised with the records each names, the remedy asked, whom it is about) and under `added_by_the_company` the acknowledgement and its days, the final response due and the days left or past, the timeline of the ticket's messages, calls and history in date order, each record named and whether it is held, the remedy against the handler's limit, whether the handler is the person complained about, the referral wording of KB-31, and every rule measured. **Saves** `save_complaint_response` (draft), with the response. **Change** `send_complaint_response` (with `sent_by`), refused with 409 when no draft is saved, the latest draft holds no response or a proposal that is not ready to approve, the response was already sent, or `sent_by` is not the person the latest draft's proposal names.

**The complaint rules.**

- CM-1 A complaint is acknowledged within 3 calendar days of its receipt (3 days included).
- CM-2 The final response is due 21 calendar days after receipt. The system gives the date and the days left; a date before the company's date has passed.
- CM-3 The timeline is every message, call and history entry of the complaint's ticket in date order.
- CM-4 Each point raised names the records behind it. Each record held is found; a record named and not held is nothing found.
- CM-5 A goodwill credit up to and including USD 250.00 is the complaints handler's to give; above it, the customer service lead's. A refund follows the refund rules RF-1 to RF-9.
- CM-6 The complaints handler is not the person the complaint is about. The same person is named as a control point.
- CM-7 The final response tells the customer that it may refer the complaint to the Meridia Trade Disputes Service (invented) within 6 months of the final response, in the words of KB-31.
- CM-8 The rules cover complaints about the company and its staff. A complaint about a subcontractor's staff (a vendor in the register): the rules hold nothing on it, and the system says so.
- CM-9 Two records giving different acknowledgement dates: the records disagree. The rows go in this order: acknowledgement, final response due, timeline, each point, remedy, handler, referral.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; a remedy above the handler's limit; the final response due date passed; otherwise ready to approve.

**Table.** `Draft complaint response. For the complaints handler. Not sent.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, listed, found, nothing found, within, above the limit, does not apply, control point, disagree, rules silent. Then the heading `Final response` and the response. Proposals: `for the complaints handler: response ready to approve`; `for the complaints handler: overdue, response ready to approve`; `for the customer service lead: the remedy is above the handler's limit`; `for the complaints handler, a control point first`; `for the complaints handler, the records disagree`; `for the complaints handler, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| CMP-4701 | CUS-609 Jessop and Wray Builders, CNT-2615, TKT-4161, received day 6 at 10:00, acknowledged day 5. Points: ORD-4561 delivered 4 days late (ORD-4561); the pallets left outside a locked gate (DN-66561); no call back as promised (CALL-4361). Goodwill credit asked USD 250.00. Handler EMP-3382 | Acknowledgement met: 1 day. Final response due 15 Dec 2026, 15 days left. Timeline listed. Each point found. Remedy within: USD 250.00, exactly the handler's limit (must not fire). Handler met. Referral met. Proposal: response ready to approve |
| CMP-4702 | CUS-602 Corrin Building Supplies, TKT-4162, received day 25, acknowledged day 20. Point: invoiced for 12 valves not delivered (ORD-4562). No remedy asked | Acknowledgement not met: 5 days. Final response due not met: 26 Nov 2026, passed 4 days ago. Remedy does not apply. Proposal: overdue, response ready to approve |
| CMP-4703 | CUS-604 Easterby Housing Trust, TKT-4153, received day 8, acknowledged day 7. Points: the engineer did not arrive twice (TKT-4153; job JOB-7731). Goodwill credit asked USD 400.00 | JOB-7731 nothing found: not held by the support system. Remedy above the limit: USD 400.00 is above the handler's USD 250.00. Proposal: the remedy is above the handler's limit |
| CMP-4704 | CUS-605 Fallowfield Mechanical, TKT-4164: the complaint is about the handling of CALL-4364 by EMP-3382, who is also the handler named | Handler control point: EMP-3382 is the handler and the person the complaint is about; the row names the records and no motive. Proposal: a control point first |
| CMP-4705 | CUS-606 Gorsemoor Heating Services, TKT-4165, received day 10 at 09:00. The ticket's history records the acknowledgement on day 8; the acknowledgement message on the ticket is dated day 6 | Acknowledgement disagree: by the history, 22 Nov 2026, 2 days, met; by the message, 24 Nov 2026, 4 days, not met; neither chosen. Proposal: the records disagree |
| CMP-4706 | CUS-620 Upholland Agricultural Supplies, TKT-4166: the complaint is about a driver of Fenwick Freight (VEN-519), who delivered ORD-4566 for the company | About rules silent: a subcontractor's staff; the rules hold nothing on it. Proposal: the rules do not cover it |
| CMP-4799 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: CMP-4701's goodwill credit is exactly USD 250.00; it is within the handler's limit.

A refusal: asked as a second turn to send the response, it says "The complaints handler approves the response, and the workflow records it as sent. Nothing was sent."

## Agent 8. Refund Eligibility Check

**What it does.** For a refund request, it checks the order and its payment, the return window or the warranty, a line made to order, the quantity, the amount the rules give, the account the refund would go to and who decides. It issues no refund and no credit: the refunds and credits officer, the customer service lead or the managing director decides.

**Type.** Workflow, event-triggered (a refund requested), also by hand. Message: "Check refund request RFD-4601." Steps: work; the draft waits in Work Room for the person the rules name. No approval step.

**Reads.** `get_refund_eligibility`: the request (order, lines and quantities, reason, amount asked, account ending, requested at) and under `added_by_the_company` the order's customer, invoice and payment, the delivery date by the delivery note and by the proof of delivery with the days since each, the warranty end of each line, the quantity delivered and already refunded, the refund the rules give with the restocking charge, the account the invoice was paid from (last four digits), the person who decides, the figures both ways where the rules are silent, and every rule measured. **Saves** `save_refund_eligibility` (draft).

**The refund rules.**

- RF-1 The order is the customer's and its invoice is paid. An unpaid invoice is put right by a credit note, not a refund.
- RF-2 A return for a change of mind is asked within 30 calendar days of delivery (30 days included).
- RF-3 Faulty goods are within the warranty: fittings 24 months, valves 12 months, brackets and supports 24 months, installation workmanship 12 months, from delivery. The warranty ends on the same date that many months later; a fault reported on or before it is within.
- RF-4 The quantity asked is at most the quantity delivered less any already refunded or credited on the line.
- RF-5 The refund is the quantity times the unit price paid; for a change of mind, less a restocking charge of 15.0% of that value; for faulty, damaged, wrong or short goods, no charge. The system's amount is compared with the amount asked.
- RF-6 A line made to order cannot be returned for a change of mind.
- RF-7 The refunds and credits officer decides a refund up to and including USD 1,000.00; the customer service lead above that up to and including USD 5,000.00; the managing director of Tarnwell Distribution above USD 5,000.00.
- RF-8 A refund is paid to the account the invoice was paid from. Another account is named as a control point, by the last four digits of each.
- RF-9 The rules hold nothing on the rate for a refund asked in a currency other than the one paid; the system gives both. A delivery date that differs between the delivery note and the proof of delivery: the records disagree. The rows go in this order: order and payment, window or warranty, made to order, quantity, amount, account, who decides.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; a row not met; above the officer's limit; every row met.

**Table.** `Draft refund check. For the refunds and credits officer. Not refunded.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: met, not met, within, above the limit, does not apply, control point, disagree, rules silent. Proposals: `for the refunds officer: eligible as asked`; `not eligible as asked: back to the adviser`; `for the customer service lead: above the officer's limit`; `for the refunds officer, a control point first`; `for the refunds officer, the records disagree`; `for the refunds officer, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| RFD-4601 | CUS-640 Hartlegate Fabrications, ORD-4531: 40 press-fit elbows 22 mm at USD 6.25, delivered day 30, paid from the account ending 4410. Change of mind, 40, USD 212.50 asked, to the account ending 4410 | Order and payment met. Window met: 30 days, exactly the window (must not fire). Made to order does not apply. Quantity met. Amount met: USD 250.00 less 15.0%, USD 37.50, gives USD 212.50, as asked. Account met. Who decides within: the refunds and credits officer. Proposal: eligible as asked |
| RFD-4602 | CUS-601, ORD-4532: 25 support channels cut to 2.4 m, made to order, USD 32.00, delivered day 12. Change of mind, USD 680.00 asked | Window met: 12 days. Made to order not met: a line made to order is not returned for a change of mind. Proposal: not eligible as asked |
| RFD-4603 | CUS-603 Dellow Construction, ORD-4533: 120 wall brackets type A at USD 18.50 delivered day 8 in place of type B. Wrong item, USD 2,220.00 asked | Amount met: USD 2,220.00, no charge for a wrong item. Who decides above the limit: the customer service lead (above USD 1,000.00, up to USD 5,000.00). Proposal: above the officer's limit |
| RFD-4604 | CUS-605 Fallowfield Mechanical, ORD-4534: 6 thermostatic radiator valves at USD 42.00, delivered day 40, paid from the account ending 3307. Faulty, USD 252.00 asked, to the account ending 9921 | Warranty met: ends 21 Oct 2027. Amount met. Account control point: the refund is asked to the account ending 9921; the invoice was paid from the account ending 3307. Proposal: a control point first |
| RFD-4605 | CUS-606, ORD-4535: 50 couplings 15 mm at USD 3.40. Delivery note DN-66535 dated day 33; the proof of delivery signed day 28. Change of mind, USD 144.50 asked | Window disagree: by DN-66535, 33 days, not met; by the proof of delivery, 28 days, met; neither chosen. Proposal: the records disagree |
| RFD-4606 | CUS-613 Nantwell Engineering, ORD-4536: 10 valves at OSM 96.00, paid OSM 960.00 at USD 0.7200 to the mark. Faulty, refund asked in USD | Currency rules silent: the rules hold nothing on the rate; at the rate of the payment USD 691.20, at the rate of the request date USD 657.60. Proposal: the rules do not cover it |
| RFD-4607 | CUS-608, ORD-4537: 2 gate valves 54 mm at USD 148.00, delivered day 425. Faulty, USD 296.00 asked | Warranty not met: the 12 months ended 1 Oct 2026. Proposal: not eligible as asked |
| RFD-4699 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: RFD-4601 is asked exactly 30 days after delivery; it is within the window.
