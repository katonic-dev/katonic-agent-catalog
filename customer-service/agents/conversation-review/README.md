# Conversation Review

Each Monday reviews the week's sample of calls and chats, or one call or chat when a member of the customer service team asks, against the company's quality checklist QR-1 to QR-9, so that the quality and training lead starts from the records and not from memory: the identity check before the first account detail, the wrap-up code, each help article sent and whether it is current, each commitment and its follow-up, a refund, credit or replacement promised and its record, each hold on a call (180 seconds at most), the ticket's id given, the wrap-up code against the ticket and a request that the conversation not be kept. For a week it gives the gaps by step and by topic. A refund promised with no record is named as a control point, accusing no one. It names no adviser and scores no one. It contacts no one and changes nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 09:00 for the week just ended, or a member of the customer service team, for one call or chat or for a week |
| How people meet it | The [Quality and knowledge desk](../../desks/quality-and-knowledge/README.md), for the quality and training lead. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the conversation without its adviser, its ticket, the order, the articles sent and the system's measure of each step, in one read; or the week's sample with the gaps counted, in one read; and the service rules, for a follow-up question |
| Changes | Saves a draft review, kept on the conversation or as SMP-<week>. The draft shares nothing and changes no conversation, ticket or order |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder, as two workflows: the week's sample and one conversation. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the review, every time. One read gives the conversation as the system holds it without its adviser, then what the system worked out: one row for each step of the checklist with a rule, a standing and the system's sentence. A week's read gives the sample, one row for each step with its gaps, their conversations and topics, the gaps by topic, and a row of its own for each conversation at a control point, with records that disagree or one the rules do not cover.
- Writes one row for each row, with the system's sentence and its standing as the mark: met, not met, does not apply, gaps found, no gap, control point, disagree or rules silent. It judges no row again and works out no time, no hold and no count.
- Marks a hold of exactly 180 seconds met, with the system's sentence that says so.
- Where the wrap-up code and the ticket give a different outcome, shows each and chooses neither.
- Where the customer asked that the conversation not be kept, gives the system's sentence that the rules hold nothing on reviewing it and marks the row rules silent.
- Names a refund, credit or replacement promised with no record on the order in its row, marked control point, with the words said and the order, and names no motive.
- Names no adviser, by name or by employee id, and scores no one. The support system gives the conversation without its adviser.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no gap found; process gaps to note; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Name, score, rank or compare an adviser, or say who handled a conversation.
- Contact a customer, raise a refund, credit or replacement, or change a ticket or an order.
- Work out a time, a hold, a count or a date of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run. The review is a draft for the quality and training lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the chat form. The workflow form has no model step.
- The company's support system, connected as an imported API or as its MCP server, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the conversation, its ticket, its order and its articles, so the agent reads none of them apart, and no operation that reads an adviser or an employee.
- The Quality and knowledge desk, which sends the conversation's id or the week, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. A workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. This agent is built as two workflows from that folder, the week's sample and one conversation, because there is no Branch step and the two reads take different ids. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the five tools above and no others.
4. The draft saves do not wait for approval. Before the first publish, add an "Auto-approve" row for `save_conversation_review` and for `save_review_sample` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft conversation review. For the quality and training lead. Not shared.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Step cell is never a dash) with one row for each row the system gives, and a last line that starts "Proposal:".
6. The sixteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the triggers, the forms, the messages and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Conversation Review" (a week) or "Conversation Review, one conversation".
- **The forms.** One field each: "Week (the week of its first day, such as the week of 23 Nov 2026; or last week)", or "Call or chat (its id)".
- **What a run does.** The week's workflow takes the message "Review the sample for" with the week; the conversation's takes "Review conversation" with the id. They are the messages the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each Monday at 09:00, carrying the words last week, which the support system reads as the week just ended. On the invented company, whose date is pinned at 30 November 2026 (a Monday), that is the week of 23 Nov 2026.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the quality and training lead.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CHT-4401`: every step met; KB-5 reviewed 45 days before, current; the commitment followed up on TKT-4191. Proposal: no gap found.
- `CHT-4402`: the identity checked after the first account detail; a commitment with no follow-up; the ticket's id not given. Proposal: process gaps to note.
- `CHT-4403`: KB-27 reviewed 400 days before, not current; "We'll refund the difference on ORD-4516." with no refund request: a control point. Proposal: a control point first.
- `CHT-4404`: resolved by the wrap-up code, open by TKT-4194: disagree. Proposal: the records disagree.
- `CHT-4405`: the customer asked that the chat not be kept: rules silent. Proposal: the rules do not cover it.
- `CALL-4311`: a hold of exactly 180 seconds, met. Proposal: no gap found.
- `CALL-4312`: a hold of 260 seconds, not met. Proposal: process gaps to note.
- The week of 23 Nov 2026: SMP-2026-11-23, seven conversations; gaps for identity, articles, commitment, hold and ticket id; by topic, missing or short items 3, returns for a change of mind 2, no topic 1; CHT-4403, CHT-4404 and CHT-4405 in rows of their own. Proposal: a control point first.
- The week of 30 Nov 2026: the week ends on 6 Dec 2026. The set reply, and nothing is saved.
- `CHT-4499`: the system holds no such conversation. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The quality and training lead decides what is taught and to whom, settles a disagreement between the wrap-up code and the ticket, and looks first at a refund promised with no record. Where the customer asked that the conversation not be kept, the customer service lead rules. The agent decides nothing, names no adviser, judges no one and changes nothing.
