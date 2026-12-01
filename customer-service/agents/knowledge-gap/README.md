# Knowledge Gap

On the first day of each month, or for a month when a member of the customer service team asks, lists the topics customers asked about in a month that has ended that no published help article covers, with the count and up to three example contacts, so that the knowledge base owner knows which articles to write. It also names the topics whose article is past its review, held only as a draft not published, or covered by two articles that give different figures for the same thing, and counts the topics answered by a current article in one row. Every count, date and mark is the support system's. It writes, changes and publishes no article.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the first day of each month at 07:00 for the month just ended, or a member of the customer service team, for one month |
| How people meet it | The [Quality and knowledge desk](../../desks/quality-and-knowledge/README.md), for the knowledge base owner. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the topics coded on the month's emails, chats, calls and tickets, their covering articles with review dates, published state and figures, and the system's measure of each, in one read; and the service rules, for a follow-up question |
| Changes | Saves a draft list, kept as KGL-<month>. The draft writes and publishes nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the list, every time. One read gives the month and the contacts coded in it by topic, then what the system worked out: the topics answered by a current article in one row, and one row for each other topic by its number, with a rule, a standing and the system's sentence.
- Writes one row for each row, with the system's sentence and its standing as the mark: listed, gap, below the threshold, review due, draft held, disagree or rules silent. It judges no row again and works out no count, no date and no review age.
- Marks a topic asked exactly 3 times with no published article a gap, with the system's sentence that says so; fewer is below the threshold.
- Where two published articles give different figures for the same thing, gives each after its article and chooses neither.
- Where contacts are coded Other, gives the system's sentence that the rules hold nothing on them and marks the row rules silent.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: gaps to write; articles to review; no gap found; the records disagree; or the rules do not cover it.
- For a month that has not ended, gives the system's sentence and saves nothing.

## What it does not do

- Write, change, review or publish a help article, or write an article's text.
- Say which of two articles that disagree is right, or correct either.
- Work out a count, a date or a review age of its own, or mark a row by its own reading.
- Say who coded a contact, or judge a person.
- Guarantee the same words on every run. The list is a draft for the knowledge base owner. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the chat form. The workflow form has no model step.
- The company's support system, connected as an imported API or as its MCP server, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The list read already names each article with its review date and published state, so the agent reads no article apart.
- The Quality and knowledge desk, which sends the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. A workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the three tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_knowledge_gaps` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft knowledge gaps. For the knowledge base owner. Not published.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Topic cell is never a dash) with one row for each row the system gives, and a last line that starts "Proposal:".
6. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Knowledge Gap".
- **The form.** One field, "Month (its name and year, such as October 2026; or last month)".
- **What a run does.** It takes the message "List the knowledge gaps for" with the month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, on the first day of each month at 07:00, carrying the words last month, which the support system reads as the month just ended.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the knowledge base owner.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- October 2026: TP-1 answered by KB-5; TP-9 review due (KB-16 last reviewed 400 days before); TP-12 a gap with 4 contacts; TP-13 a gap with exactly 3; TP-14 below the threshold with 2; TP-15 draft held (KB-38 not published). Proposal: gaps to write.
- September 2026: TP-7, on the return window for a change of mind, 30 calendar days by KB-12 and 28 days by KB-27: disagree. Proposal: the records disagree.
- August 2026: TP-20, 3 contacts coded Other: rules silent. Proposal: the rules do not cover it.
- November 2026: the month ends on 30 Nov 2026. The set reply, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The knowledge base owner decides which articles are written or reviewed, and settles two articles that disagree. Where contacts are coded Other, the customer service lead rules. The agent decides nothing, writes and publishes nothing, and judges no one.
