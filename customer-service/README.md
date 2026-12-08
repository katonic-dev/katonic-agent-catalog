# AI agents for customer service: 19 examples with tests

Nineteen AI agent examples for a customer service team: ticket and email triage, reply drafting, call summaries, customer context, refund and goodwill checks, complaint responses, conversation review for quality, knowledge gaps and more.

A department starter pack: a customer service team can build them on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same simulated company as the finance, HR and procurement packs, Tarnwell Group: three legal entities in the simulated country Meridia, about 1,200 staff, and one shared customer service team that answers the trade customers of all three.

The simulated company's systems run with their tests in [demo-company](../demo-company/README.md). [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) says what was read before the design was written.

Every agent follows one rule: it prepares the work, and a named member of staff decides. No agent sends a reply to a customer, issues a refund, credit or replacement, opens, assigns, merges, reopens or closes a ticket, changes a customer record or publishes a help article.

## Four things to know before you read the tables

- **A department pack.** Nineteen agents, one proven example of each kind of work a customer service team does, for a customer in any industry.
- **A workflow agent is a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. Its `workflow/` folder holds the steps and the code.
- **The system does the sums.** Service level targets, ages, days since delivery, warranty ends, refund amounts with the restocking charge, open loads, counts of contacts by topic, theme shares and average scores come from the company's systems as figures. The agent's work is the reading and the writing.
- **A control point stands on its own row.** A card number in an email, another customer's order, a caller who is not an authorised contact, a refund asked to another account, a priority lowered by its own owner after its target passed: each is given as the record that holds it, in a row of its own, and no one is accused. No adviser is scored or named in a review.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Contacts** | | | |
| | [Contact Triage](agents/contact-triage/) | Model-led: reads an email or a new ticket in the customer's own words for the triage lead, each matter its own proposed item with the system's route; replaces Email Triage and Ticket Triage | Workflow, event-triggered | Contacts desk |
| 1 | [Email Triage](agents/email-triage/) | Now part of Contact Triage: the folder is kept for its tests and points to it | Workflow, event-triggered | Contacts desk |
| 2 | [Ticket Triage](agents/ticket-triage/) | Now part of Contact Triage: the folder is kept for its tests and points to it | Workflow, event-triggered | Contacts desk |
| 3 | [Customer Context](agents/customer-context/) | Gathers a customer's recent contacts, open tickets with their targets, orders, promised updates and authorised contacts into one view for the adviser | Workflow, event-triggered | Contacts desk |
| 4 | [Call Summary](agents/call-summary/) | Model-led: reads the call's transcript, goes back for the orders and tickets it names, checks each commitment against a recorded follow-up and proposes reason and outcome codes; code holds every quote and figure to what was read, and the adviser saves the note | Workflow, event-triggered | Contacts desk |
| | **Resolutions** | | | |
| 5 | [Reply Drafting](agents/reply-drafting/) | Drafts the reply to a customer's latest message from the ticket, the order, open promises and the help articles that are current, for the adviser to edit and send | Workflow, event-triggered | Resolutions desk |
| 6 | [Escalation Preparation](agents/escalation-preparation/) | Lists the open tickets that meet an escalation rule, with the records behind each, for the customer service lead | Workflow, scheduled | Resolutions desk |
| 7 | [Complaint Response Drafting](agents/complaint-response-drafting/) | Model-led, a team of three: a reader finds each point in the customer's letter with the records behind it, a drafter writes the final response sentence by sentence, a checker marks each sentence; code holds quotes, dates, figures and the remedy limit; the complaints handler approves before it is recorded as sent | Workflow, event-triggered, with an approval | Resolutions desk |
| 8 | [Refund Eligibility Check](agents/refund-eligibility-check/) | Checks a refund request against the order, the payment, the return window or warranty, the amount the rules give, the account and who decides | Workflow, event-triggered | Resolutions desk |
| | **Quality and knowledge** | | | |
| 9 | [Conversation Review](agents/conversation-review/) | Checks a sampled call or chat against the quality checklist and reports the week's gaps by step and topic, naming no adviser | Workflow, scheduled | Quality and knowledge desk |
| 10 | [Knowledge Gap](agents/knowledge-gap/) | For a month, the topics customers asked about that no published article covers, with counts and examples, and the articles to review | Workflow, scheduled | Quality and knowledge desk |
| 11 | [Feedback Theme](agents/feedback-theme/) | For a month, groups the survey comments into themes with counts, averages and examples, names removed | Workflow, scheduled | Quality and knowledge desk |
| 12 | [Self-Service Answer](agents/self-service-answer/) | Answers a general question from the published help centre articles, with the article cited, and hands anything about a customer's own account to an adviser | Conversational, answering | Chat |
| | **Started from Work Room** | | | |
| 13 | [Service Level Breach Review](agents/service-level-breach-review/) | For a day, lists the open tickets that breached their first response or resolution target and those about to breach that day or the next, with the reason for each | Workflow, acting | Work Room, Automations |
| 14 | [Repeat Contact Analysis](agents/repeat-contact-analysis/) | For a month that has ended, the customers who came back on the same matter within 7 days, with the reason recorded, and the repeat rate against its target | Workflow, acting | Work Room, Automations |
| 15 | [Goodwill Credit Check](agents/goodwill-credit-check/) | For a proposed goodwill credit, the proposer's limit, the customer's goodwill in 365 days, the reason and the ticket it names | Workflow, acting | Work Room, Automations |
| 16 | [Vulnerable Customer Flag Review](agents/vulnerable-customer-flag-review/) | For one conversation, proposes a vulnerable customer flag for the customer service lead to decide: each indicator with the whole line it rests on and its handling step | Workflow, acting | Work Room, Automations |
| 17 | [Macro and Template Audit](agents/macro-and-template-audit/) | For one set of reply templates, each policy value quoted against the value in force and each last review against the 180 days allowed | Workflow, acting | Work Room, Automations |
| 18 | [Handover Note Preparation](agents/handover-note-preparation/) | For one handover between advisers, each item's state against the handover time in the order of its time due | Workflow, acting | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## Simulated data

Tarnwell Group does not exist. Every entity, employee, customer, contact, order, ticket, call, refund, complaint, comment and help article of it in this repository is simulated. No law, regulator, dispute service, standard body or product in this pack is real.
