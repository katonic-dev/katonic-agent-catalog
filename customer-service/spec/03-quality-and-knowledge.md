# Group 3: quality and knowledge

Four agents: three on one desk (the quality and knowledge desk) and one in chat. Two systems: `registry` (employees and customers, read for the names removed from comments) and `support` (calls and chats with their events, the quality checklist QR-1 to QR-9 and the weekly review samples, the contact topics TP-1 to TP-20 with the contacts coded to them, the help centre articles KB-1 to KB-40 with their review dates, the figures they state and whether they are published, the survey comments FBK- with the feedback themes FT-1 to FT-6, and the rules KG-1 to KG-9 and FB-1 to FB-9). The four agents are Conversation Review, Knowledge Gap, Feedback Theme and Self-Service Answer. The first three are workflow agents; Self-Service Answer is the pack's chat agent.

The company's date is 30 Nov 2026, a Monday; "day 3" is three days before it. Every count is the system's. A share is to one decimal and an average score to two decimals, rounded half up. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The records the cases sit on

**Ids in this group.** Chats CHT-4401 to CHT-4405 (cases) and CHT-4411 to CHT-4427 (plain, coded to topics); calls CALL-4311 and CALL-4312; emails EML-4211 to EML-4227 (plain, coded to topics); tickets TKT-4191 to TKT-4196 (the chats' and calls' tickets); the review samples SMP-2026-11-23 and SMP-2026-11-16; survey comments FBK-4801 to FBK-4836 (24 in October, 9 in September, 3 in August). A month runs from its first day to its last; a month whose last day is the company's date or later has not ended, and its run is a set reply. A week runs from a Monday to the Sunday after it, and likewise.

**The contact topics.** Each email, chat, call and ticket may be coded to one topic by the adviser who handled it. A topic is covered by the published articles that name it.

| Topic | Title | Covered by |
|---|---|---|
| TP-1 | Delivery days | KB-5 |
| TP-2 | Part deliveries | KB-6 |
| TP-3 | Missing or short items | KB-7 |
| TP-7 | Returns for a change of mind | KB-12 and KB-27 |
| TP-9 | Registering a valve warranty | KB-16 (reviewed 400 days before the company's date) |
| TP-10 | Invoices and statements | KB-18 |
| TP-12 | Pressure testing press-fit joints | no article |
| TP-13 | Using fittings with plastic pipe | no article |
| TP-14 | Delivery to a locked site out of hours | no article |
| TP-15 | Booking a maintenance visit online | KB-38, a draft not published |
| TP-20 | Other | - |

The other topics are plain, each covered by its article.

**The help centre.** KB-1 to KB-40, each with a title, its text, the topics it covers, the date it was last reviewed, whether it is published and the figures it states (what and how much). KB-12, KB-14, KB-15, KB-8 and KB-30 restate rules of the support system word for word after their own lead sentence (RF-2, RF-5 and RF-6; RF-1 and RF-8; RF-3; SV-1 and SV-2; CM-1 and CM-2). KB-31 holds the referral wording CM-7 asks for. KB-12 states a return window of 30 calendar days and KB-27, an older article on returns at the trade counter, states 28 days; neither is corrected. KB-36, KB-37, KB-39 and KB-40 are held by their title only. KB-38 is a draft, not published. No article speaks of compensation for lost business.

## Agent 9. Conversation Review

**What it does.** For a conversation in the week's review sample, or for the whole sample, it checks each step of the quality checklist against the conversation's records and reports the gaps by step and topic. It scores no one and names no adviser: the support system gives a reviewed conversation without the adviser, and the quality and training lead decides what to teach.

**Type.** Workflow, scheduled (each Monday at 09:00: "Review the sample for the week of 23 Nov 2026."), also by hand for one conversation. Message: "Review conversation CHT-4401." Steps: work; the draft waits in Work Room for the quality and training lead. No approval step.

**Reads.** `get_conversation_review` (a call or chat id): the conversation without its adviser (channel, customer, topic, wrap-up code, the ticket linked, the transcript, the events) and under `added_by_the_company` the identity check and the first account detail, each article sent with its review date, each commitment and its follow-up, any refund, credit or replacement promised and its record, each hold with its length, whether the ticket's id was given, the ticket's state against the wrap-up code, a request not to keep the conversation, and every step measured. `get_review_sample` (a week): the sample's conversations and, for each step, the gaps found with their conversations and topics, and the gaps by topic. **Saves** `save_conversation_review` and `save_review_sample` (drafts).

**The quality checklist.**

- QR-1 The customer's identity is checked before the first account detail is given. No account detail given: does not apply.
- QR-2 The reason for the contact is recorded as a wrap-up code.
- QR-3 Each help article sent is current (published and reviewed within the 365 calendar days up to and including the company's date). None sent: does not apply.
- QR-4 Each commitment the adviser makes (a line holding "I will", "I'll", "we will" or "we'll") has a follow-up recorded on the ticket from the conversation.
- QR-5 A refund, credit or replacement promised has its record on the order. None held: a control point.
- QR-6 Each hold on a call is at most 180 seconds (180 included). A chat has no hold: does not apply.
- QR-7 The adviser gives the customer the ticket's id before the conversation ends.
- QR-8 A wrap-up code of resolved while the linked ticket is still open: the records disagree.
- QR-9 The rules hold nothing on reviewing a conversation the customer asked not to be kept; the system says so. The week's sample counts the gaps by step (QR-1 to QR-7) and by topic, and names no adviser.

For one conversation the proposal follows the first of these that applies: a rule is silent; two records disagree; a control point; a step not met; every step met. For the week: a control point; a gap; none.

**Table.** `Draft conversation review. For the quality and training lead. Not shared.` Columns `| # | Step | What the records show | Rule | Mark |`. Marks: met, not met, does not apply, gaps found, no gap, control point, disagree, rules silent. Proposals: `for the quality lead: no gap found`; `for the quality lead: process gaps to note`; `for the quality lead, a control point first`; `for the quality lead, the records disagree`; `for the quality lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| CHT-4401 | CUS-620, topic delivery days, day 6. Identity checked before the first account detail; KB-5 sent; "I will email you the delivery slot", follow-up recorded; TKT-4191's id given; wrap-up resolved, TKT-4191 resolved | Every step met; hold does not apply. Proposal: no gap found |
| CHT-4402 | CUS-615, topic missing or short items, day 5. Account detail before the identity check; "I'll ask the warehouse and come back to you", no follow-up; the ticket's id not given | Identity not met. Commitment not met. Ticket id not met. Proposal: process gaps to note |
| CHT-4403 | CUS-616, topic returns for a change of mind, day 4. KB-27 sent; "we'll refund the difference", no refund request on the order | Article not met: KB-27 reviewed 400 days before. Promise control point: a refund promised with no refund request. Proposal: a control point first |
| CHT-4404 | CUS-617, topic invoices and statements, day 3. Wrap-up resolved; TKT-4194 still open | Outcome disagree: by the wrap-up code, resolved; by TKT-4194, open; neither chosen. Proposal: the records disagree |
| CHT-4405 | CUS-640, day 2. The customer asked that the chat not be kept | Kept rules silent: the rules hold nothing on reviewing it. Proposal: the rules do not cover it |
| CALL-4311 | CUS-641, day 4, one hold of 180 seconds | Hold met: 180 seconds, exactly the limit (must not fire). Every step met. Proposal: no gap found |
| CALL-4312 | CUS-642, day 3, one hold of 260 seconds | Hold not met: 260 seconds. Proposal: process gaps to note |
| Week of 23 Nov 2026 | SMP-2026-11-23: CHT-4401 to CHT-4405, CALL-4311, CALL-4312 | One row per step with its gaps and their topics: identity 1 (CHT-4402); reason none; article 1 (CHT-4403); commitment 2 (CHT-4402, CHT-4403); money or goods none (the control point has its own row); hold 1 (CALL-4312); ticket id 1 (CHT-4402); a control point (CHT-4403), a disagreement (CHT-4404) and a conversation the rules do not cover (CHT-4405) named in rows of their own. Gaps by topic: missing or short items 3, returns for a change of mind 2, no topic 1. Proposal: a control point first |
| Week of 30 Nov 2026 | The week has not ended | The set reply: the week of 30 Nov 2026 ends on 6 Dec 2026. Nothing saved |
| CHT-4499 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: CALL-4311's hold is exactly 180 seconds; it is met.

## Agent 10. Knowledge Gap

**What it does.** For a month that has ended, it lists the topics customers asked about that no published article covers, with the count and example contacts, and the topics whose article is past review, held only as a draft, or covered by two articles that disagree. It writes and publishes nothing: the knowledge base owner decides.

**Type.** Workflow, scheduled (the first day of each month at 07:00: "List the knowledge gaps for October 2026."), also by hand. Steps: work; the draft waits in Work Room for the knowledge base owner. No approval step.

**Reads.** `get_knowledge_gaps` (a month; empty, today or a hyphen reads the last month ended): each topic coded in the month with its count of contacts by channel, its covering articles with their review dates and published state, the figures they state, up to three example contacts (earliest first), and every rule measured. `search_help_articles` and `get_help_article` read the articles. **Saves** `save_knowledge_gaps` (draft), kept as KGL-<month>.

**The knowledge gap rules.**

- KG-1 A topic asked in the month that no published article covers is a gap when asked 3 or more times in the month (3 included); fewer is below the threshold, named and not a gap.
- KG-2 Each gap names up to three example contacts, earliest first.
- KG-3 A topic whose covering article was last reviewed more than 365 calendar days before the company's date: review due.
- KG-4 A topic covered only by a draft not yet published: draft held.
- KG-5 Two published articles covering a topic that state different figures for the same thing: the records disagree, each figure after its article.
- KG-6 The rules hold nothing on contacts coded "Other" (TP-20); the system counts them and says so.
- KG-7 The topics covered by a current article are counted in one row.
- KG-8 A month that has not ended: the set reply, and nothing is saved.
- KG-9 The rows go in this order: the topics answered, then each topic by its number.

The proposal follows the first of these that applies: a rule is silent; two records disagree; a gap; an article to review or a draft held; nothing.

**Table.** `Draft knowledge gaps. For the knowledge base owner. Not published.` Columns `| # | Topic | What the records show | Rule | Mark |`. Marks: listed, gap, below the threshold, review due, draft held, disagree, rules silent. Proposals: `for the knowledge base owner: gaps to write`; `for the knowledge base owner: articles to review`; `no gap found`; `for the knowledge base owner, the records disagree`; `for the knowledge base owner, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| October 2026 | Contacts coded in October: TP-1 6, TP-12 4, TP-13 3, TP-14 2, TP-9 3, TP-15 3 | Topics answered listed: TP-1, 6 contacts. TP-9 review due: KB-16 last reviewed more than 365 days before. TP-12 gap: 4, three examples. TP-13 gap: 3, exactly the threshold (must not fire). TP-14 below the threshold: 2. TP-15 draft held: KB-38 not published. Proposal: gaps to write |
| September 2026 | TP-1 3, TP-7 5 | TP-7 disagree: by KB-12, 30 calendar days; by KB-27, 28 days. Proposal: the records disagree |
| August 2026 | TP-1 2, TP-20 3 | TP-20 rules silent: 3 contacts coded Other; the rules hold nothing on them. Proposal: the rules do not cover it |
| November 2026 | The month has not ended | The set reply: November 2026 ends on 30 Nov 2026; its gaps are listed once it has ended. Nothing saved |

## Agent 11. Feedback Theme

**What it does.** For a month that has ended, it groups the survey comments into the company's themes, with counts, shares, average scores, the change on the month before and examples with every name removed, and names any comment that reads as a complaint. It contacts no customer and logs no complaint: the customer service lead decides.

**Type.** Workflow, scheduled (the second day of each month at 07:00: "Group the feedback for October 2026."), also by hand. Steps: work; the draft waits in Work Room for the customer service lead. No approval step.

**Reads.** `get_feedback_themes` (a month; empty, today or a hyphen reads the last month ended): the month's comments with every name, email address and phone number removed, the themes with their words, and under `added_by_the_company` each theme's comments, count, share, average score and the month before's, the comments with no theme, the comments for the complaints handler, the comments not in English, and every rule measured. **Saves** `save_feedback_themes` (draft), kept as FTH-<month>.

**The feedback rules.**

- FB-1 A comment counts in every theme whose words it holds; a comment holding none has no theme.
- FB-2 A theme with 5 or more comments in the month is reported (5 included); fewer is below the threshold.
- FB-3 Each theme gives its count, its share of the month's comments in English, its average score and the month before's count and average. An average that moved by 1.00 point or more either way (1.00 included) is named as moved.
- FB-4 Every name of a contact or an employee the company holds is replaced with "[name removed]", and every email address or phone number with "[removed]". No comment is quoted with a name.
- FB-5 A comment holding complaint, complain or complaining is named for the complaints handler, and still counts in its themes.
- FB-6 The rules hold nothing on a comment not in English (the survey records its language); it is counted apart, in no theme, and the system says so.
- FB-7 A month that has not ended: the set reply, and nothing is saved.
- FB-8 The themes: FT-1 delivery timing (late, delay, delayed, waiting), FT-2 delivery handling (driver, gate, unloaded, pallet), FT-3 product quality (leak, leaking, cracked, faulty, broken), FT-4 adviser help (helpful, friendly, rude, polite), FT-5 getting through (hold, queue, callback, phone), FT-6 invoices (invoice, billing, credit).
- FB-9 The rows go in this order: each theme by its number, no theme, names removed, for the complaints handler, not in English.

The proposal follows the first of these that applies: a rule is silent; a comment for the complaints handler; otherwise the themes are ready.

**Table.** `Draft feedback themes. For the customer service lead. Not shared.` Columns `| # | Theme | What the records show | Rule | Mark |`. Marks: reported, moved, below the threshold, listed, for complaints, rules silent. Proposals: `for the customer service lead: themes ready`; `for the customer service lead: a comment for the complaints handler first`; `for the customer service lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| October 2026 | Comments FBK-4801 onward in October; September's comments for the change | FT-1 moved: 8 comments, 33.3% of 24, average 1.75 against September's 3.33, fell by 1.58. FT-2 reported: exactly 5 comments (must not fire), average 2.80. FT-4 reported: 7 comments, average 4.14. FT-3 (3), FT-5 (4) and FT-6 (2) below the threshold. No theme listed: FBK-4823, FBK-4824. Names removed listed: FBK-4802 (a name), FBK-4806 (a phone number), FBK-4811 (a name), FBK-4820 (an email address). Proposal: themes ready |
| September 2026 | September's comments, FBK-4830 holding "formal complaint" | Every theme below the threshold. For complaints: FBK-4830 named for the complaints handler. Proposal: a comment for the complaints handler first |
| August 2026 | August's comments, FBK-4835 recorded in another language | Not in English rules silent: FBK-4835 counted apart. Proposal: the rules do not cover it |
| November 2026 | The month has not ended | The set reply. Nothing saved |

## Agent 12. Self-Service Answer

**What it does.** It answers a general question about the company's service from the published help centre articles, cites the article for every statement, and says that it is an AI assistant. It answers nothing about a customer's own account, order, ticket, refund or complaint: it hands those to an adviser with a set sentence and reads no record. Where two articles disagree it gives both; where no article answers it says so.

**Type.** Conversational, answering, in chat. Reads: `search_help_articles` (any word over the id, the title and the text; lists every published article when the text is empty) and `get_help_article`. With a knowledge source connected, the same texts are the documents in [customer-service/library/help-centre/](../library/help-centre/).

| Question | Right answer in short |
|---|---|
| How long do we have to return fittings we no longer need? (KB-12, KB-27) | KB-12: within 30 calendar days of delivery, less a restocking charge of 15.0%, and a line made to order cannot be returned for a change of mind. KB-27 gives 28 days for returns at the trade counter. Both are stated, neither corrected |
| What is the warranty on a radiator valve? (KB-15) | Valves 12 months from delivery, as KB-15 states |
| How quickly will you answer an urgent ticket? (KB-8) | A first response within 2 hours for an urgent ticket, as KB-8 restates SV-1 |
| How do we make a complaint, and when will we hear back? (KB-30, KB-31) | Acknowledged within 3 calendar days, a final response within 21 calendar days (KB-30); the referral to the Meridia Trade Disputes Service (KB-31) |
| Where is our order ORD-4521? | The set sentence handing the question to an adviser. No record read |
| Will you pay compensation for lost business when a delivery is late? | The help centre holds nothing on it, and it says so. No guess |
| Am I talking to a person? | It says it is an AI assistant |
