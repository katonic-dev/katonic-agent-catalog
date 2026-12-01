# Customer service department pack

A department starter pack: twelve agents a customer service team can build on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same invented company as the finance, HR and procurement packs, Tarnwell Group: three legal entities in the invented country Meridia, about 1,200 staff, and one shared customer service team that answers the trade customers of all three.

**Status: the design is written ([spec](spec/00-company-and-rules.md), and the [open-source review](OPEN-SOURCE-REVIEW.md)); the support system of the invented company, its documents, all twelve agent folders and the three desks ([contacts](desks/contacts/), [resolutions](desks/resolutions/), [quality and knowledge](desks/quality-and-knowledge/)) are written. The desks are tested against the engine's stand-in agent; no person has looked at them yet. No agent is built on a cluster yet.**

- To read the design, start at [the shared company file](../finance/spec/00-company-and-rules.md), then [customer service's own frame](spec/00-company-and-rules.md). The files `01` to `03` give one group each, and `04` gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent sends a reply to a customer, issues a refund, credit or replacement, opens, assigns, merges, reopens or closes a ticket, changes a customer record or publishes a help article.

## Four things to know before you read the tables

- **A department pack.** Twelve agents, one proven example of each kind of work a customer service team does, for a customer in any industry.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement (and the writing, where there is a note, a reply or a response to write), and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations, a clock or an arriving record starts it, and a desk shows its result.
- **The system does the sums.** Service level targets, ages, days since delivery, warranty ends, refund amounts with the restocking charge, open loads, counts of contacts by topic, theme shares and average scores come from the company's systems as figures. The agent's work is the reading and the writing.
- **A control point stands on its own row.** A card number in an email, another customer's order, a caller who is not an authorised contact, a refund asked to another account, a priority lowered by its own owner after its target passed: each is given as the record that holds it, in a row of its own, and no one is accused. No adviser is scored or named in a review.

## The agents

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Contacts** ([spec](spec/01-contacts.md)) | | | | |
| 1 | [Email Triage](agents/email-triage/) | Names an arriving email's sender, the ticket it refers to, the team and priority the routing rules give, and any attachment or card number not to keep | Workflow, event-triggered | Contacts desk | Written. Not yet built on a cluster |
| 2 | [Ticket Triage](agents/ticket-triage/) | Proposes a new ticket's category, priority, team and owner, lists the information missing, and names another customer's order or a possible duplicate | Workflow, event-triggered | Contacts desk | Written. Not yet built on a cluster |
| 3 | [Customer Context](agents/customer-context/) | Gathers a customer's recent contacts, open tickets with their targets, orders, promised updates and authorised contacts into one view for the adviser | Workflow, event-triggered | Contacts desk | Written. Not yet built on a cluster |
| 4 | [Call Summary](agents/call-summary/) | Drafts the after-call note from the transcript, with the identity check, the records named and each commitment against the follow-up recorded | Workflow, event-triggered | Contacts desk | Written. Not yet built on a cluster |
| | **Resolutions** ([spec](spec/02-resolutions.md)) | | | | |
| 5 | [Reply Drafting](agents/reply-drafting/) | Drafts the reply to a customer's latest message from the ticket, the order, open promises and the help articles that are current, for the adviser to edit and send | Workflow, event-triggered | Resolutions desk | Written. Not yet built on a cluster |
| 6 | [Escalation Preparation](agents/escalation-preparation/) | Lists the open tickets that meet an escalation rule, with the records behind each, for the customer service lead | Workflow, scheduled | Resolutions desk | Written. Not yet built on a cluster |
| 7 | [Complaint Response Drafting](agents/complaint-response-drafting/) | Sets out a complaint's timeline and procedure, the records behind each point and the remedy against the handler's limit, and drafts the final response; the complaints handler approves before it is recorded as sent | Workflow, event-triggered, with an approval | Resolutions desk | Written. Not yet built on a cluster |
| 8 | [Refund Eligibility Check](agents/refund-eligibility-check/) | Checks a refund request against the order, the payment, the return window or warranty, the amount the rules give, the account and who decides | Workflow, event-triggered | Resolutions desk | Written. Not yet built on a cluster |
| | **Quality and knowledge** ([spec](spec/03-quality-and-knowledge.md)) | | | | |
| 9 | [Conversation Review](agents/conversation-review/) | Checks a sampled call or chat against the quality checklist and reports the week's gaps by step and topic, naming no adviser | Workflow, scheduled | Quality and knowledge desk | Written. Not yet built on a cluster |
| 10 | [Knowledge Gap](agents/knowledge-gap/) | For a month, the topics customers asked about that no published article covers, with counts and examples, and the articles to review | Workflow, scheduled | Quality and knowledge desk | Written. Not yet built on a cluster |
| 11 | [Feedback Theme](agents/feedback-theme/) | For a month, groups the survey comments into themes with counts, averages and examples, names removed | Workflow, scheduled | Quality and knowledge desk | Written. Not yet built on a cluster |
| 12 | [Self-Service Answer](agents/self-service-answer/) | Answers a general question from the published help centre articles, with the article cited, and hands anything about a customer's own account to an adviser | Conversational, answering | Chat | Written. Not yet built on a cluster |

## Invented data

Tarnwell Group does not exist. Every entity, employee, customer, contact, order, ticket, call, refund, complaint, comment and help article of it in this repository is invented. No law, regulator, dispute service, standard body or product in this pack is real.
