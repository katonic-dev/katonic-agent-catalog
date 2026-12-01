# The company and the rules

The customer service pack shares its company, its systems and its rules with the finance, HR and procurement packs. The one file for all of them is [finance/spec/00-company-and-rules.md](../../finance/spec/00-company-and-rules.md): read it first. It is binding for this pack too.

What is customer service's own:

- **The team.** Tarnwell Group has one shared customer service team for its three entities, in Tarnwell Distribution's customer service department (DEP-21, cost centre CC-121, at Ferry Row), led by the customer service lead (EMP-3043 Imogen Hartree in the register). Its customers are the trade customers of the register (CUS-601 to CUS-620 and CUS-640 to CUS-644): builders' merchants, contractors, housing and property owners, installers. They write to three mailboxes (`orders@tarnwell-group.example`, `service@tarnwell-group.example`, `accounts@tarnwell-group.example`), phone, chat on the website and fill in the web form.
- **The systems customer service reads.** `registry` (employees, customers, vendors) and `support`, the pack's own system: the service profile of each customer with its authorised contacts, the customer contacts, the customers' orders as the service desk holds them (lines, promised and delivered dates, the delivery note and the proof of delivery, the invoice and the payment), the five service teams and their routing words, inbound emails, tickets with their messages and history, calls with their transcripts and events, chats, refund requests, complaints, the service levels, the help centre's articles KB-1 to KB-40, the contact topics, the quality checklist and its weekly sample, the survey comments and their themes, and the service rules.
- **The area files.** [01-contacts.md](01-contacts.md) (group 1, the contacts desk), [02-resolutions.md](02-resolutions.md) (group 2, the resolutions desk), [03-quality-and-knowledge.md](03-quality-and-knowledge.md) (group 3, the quality and knowledge desk, and the help centre questions in chat), [04-desks.md](04-desks.md).
- **The one approval.** The complaints handler approves the final response to a complaint before `send_complaint_response` records it as sent, in the handler's name.
- **A customer's own matter stays with a person.** No agent sends a reply to a customer, issues a refund, credit or replacement, opens, assigns, merges, reopens or closes a ticket, changes a customer record or a contact, or publishes a help article. An adviser, a team leader, the refunds and credits officer, the complaints handler, the knowledge base owner, the quality and training lead or the customer service lead decides.
- **A control point stays a record.** A card number in an email, an attachment of a type the company does not open, an order named by a customer that belongs to another customer, a caller who is not an authorised contact, a refund asked to an account other than the one that paid, a priority lowered by a ticket's own owner after its target passed, a complaint handled by the person it is about: each is given as the record that holds it, in a row of its own. No agent accuses anyone, and none names a motive.
- **No adviser is scored.** Conversation Review reports gaps by step and topic only; the support system gives a reviewed conversation without the adviser's id, and no reply names an adviser.

## The support system

Path `/support`, record sets starting `su_`. It reads the register (`rg_`) with `.get(..., {})` and changes nothing outside its own sets. Every percentage is worked out in exact decimals and given to one decimal, rounded half up, an average score to two decimals, so a value exactly on a limit falls the way the rule says. Every count of days is in calendar days and every count of hours in calendar hours; no rule of this pack counts working days or working hours. Amounts are in USD to the cent, except where a case says OSM.

### Ids, fixed

| Record | Ids |
|---|---|
| Customer contact | CNT-2601 to CNT-2699 |
| Service profile of a customer | SVP-<customer>, for example SVP-CUS-601 |
| Customer order (as the service desk holds it) | ORD-4501 to ORD-4599 |
| Inbound email | EML-4201 to EML-4299 |
| Ticket | TKT-4101 to TKT-4199 |
| Call | CALL-4301 to CALL-4399 |
| Chat | CHT-4401 to CHT-4499 |
| Refund request | RFD-4601 to RFD-4699 |
| Complaint | CMP-4701 to CMP-4799 |
| Survey comment | FBK-4801 to FBK-4899 |
| Help centre article | KB-1 to KB-40 |
| Contact topic | TP-1 to TP-20 |
| Feedback theme | FT-1 to FT-6 |
| Weekly review sample | SMP-<first day of the week>, for example SMP-2026-11-23 |
| Team; ticket category; the triage settings | TEAM-1 to TEAM-5; TCAT-1 to TCAT-6; SET-1 |
| A draft kept for a case the system works out | CTX-<customer> (customer context), ESC-<ticket> or ESC-<date> (escalation), KGL-<month> (knowledge gaps), FTH-<month> (feedback themes) |
| Service rule | SV-1 to SV-4 (service levels), EM-1 to EM-9 (email triage), TR-1 to TR-9 (ticket triage), CX-1 to CX-9 (customer context), CN-1 to CN-9 (call notes), RD-1 to RD-9 (reply drafting), ES-1 to ES-9 (escalation), CM-1 to CM-9 (complaints), RF-1 to RF-9 (refunds), QR-1 to QR-9 (quality checklist), KG-1 to KG-9 (knowledge gaps), FB-1 to FB-9 (feedback themes) |

The id ending in 99 of each kind is the id that is not held. Customer service's employees are EMP-3380 to EMP-3391, added to the register by group 1. Cases take the low ids of each range; plain records stand from 11 upward; arrivals take ids from 70 upward.

### The service levels

The four rules every group reads:

- SV-1 The first response to a ticket is due, from the time it was opened: urgent 2 hours, high 8 hours, normal 24 hours, low 72 hours.
- SV-2 A ticket is to be resolved, from the time it was opened: urgent 2 days, high 5 days, normal 10 days, low 20 days.
- SV-3 The company keeps no clock. A time due on the company's date is due today and has not passed; a time due on an earlier date has passed. A first response or a resolution recorded at or before the time due is within the target.
- SV-4 A key account's ticket or email is raised one level: low to normal, normal to high, high to urgent. Urgent stays urgent.

### The people who decide

| Role | Who | Decides |
|---|---|---|
| Triage lead | EMP-3380 Wendeline Asquith, team leader, orders and deliveries | Where an email or a new ticket goes, its priority and owner, a merge of two tickets, a reopening |
| The adviser who owns the ticket or took the call | Named on the record | The after-call note, the reply sent to the customer, what is shared with a caller |
| Refunds and credits officer | EMP-3383 Ruairi Stannard | A refund up to and including USD 1,000.00 |
| Customer service lead | EMP-3043 Imogen Hartree | A refund above USD 1,000.00 up to and including USD 5,000.00, a goodwill credit above USD 250.00, an escalation, the feedback themes, a ruling where the rules are silent |
| Managing director, Tarnwell Distribution | EMP-3032 | A refund above USD 5,000.00 |
| Complaints handler | EMP-3382 Philomena Garrard | The final response to a complaint (the approval), a goodwill credit up to and including USD 250.00 |
| Knowledge base owner | EMP-3389 Isadora Quint | The knowledge gaps, writing and reviewing help articles |
| Quality and training lead | EMP-3390 Ptolemy Ashdown | The conversation reviews and the weekly gaps |

## Types and forms

Eleven of the twelve agents are workflow agents and one, Self-Service Answer, is a chat agent answering from the published help centre articles KB-1 to KB-40. Each workflow agent is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it, started from Work Room, Automations with a form, by a clock or by an event. The one approval: in Complaint Response Drafting's workflow the complaints handler approves the final response, then `send_complaint_response` records it as sent.

Self-Service Answer is the one agent whose words a customer could read, if the company puts it on its help centre. It answers only general questions from published articles, says that it is an AI assistant, and hands every question about a customer's own account, order, ticket, refund or complaint to an adviser with a set sentence. In this pack it is tried in chat by the service team.
