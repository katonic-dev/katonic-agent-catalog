# IT How-To and Policy Q&A

Answers a question from a member of staff about the company's IT from the IT help pages only, with the page after every statement: passwords, sign-in methods, remote access, asking for access or software, a lost device, printing, and what the IT policy asks. The IT help pages are the clauses of the IT policy and the how-to pages. Every reply is in one of four answer states: answered, partly answered, not in the pages, or the pages disagree. Every figure is the page's own, and it works out no date. It never looks up or decides one person's ticket, request, account or device: for that it gives a set sentence and the page that names who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The company's IT help pages: the clauses of the IT policy, ITP-1 onwards, and the how-to pages HOW-1 to HOW-8 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the pages come from

A company keeps its IT policy and its how-to pages as documents, and this agent would answer from those documents in a knowledge source. Here the simulated company's service desk system serves each clause and each how-to page as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a page that speaks of the very thing asked, it gives the page's id, and it adds nothing where the pages are silent.

## What it does

- Searches the pages for every question, and reads only what a page says.
- Starts every reply with its state, alone on the first line: `Answered from the IT help pages.`, `Partly answered: the IT help pages say only part of this.`, `Not in the IT help pages.` or `The IT help pages disagree.`
- Where the pages answer, says which pages it used and gives the answer in plain sentences, each with its id, such as `(ITP-4)` or `(HOW-1)`, and every figure as the page writes it.
- Asked how to do something, gives the how-to page's steps in the page's order. Asked what is allowed, by when or who approves, gives the policy clause.
- Answers what was asked and no more: asked how soon a leaver returns a laptop, it gives the 5 working days, and not how long the mailbox is kept.
- Where the pages answer one part of a question and not another, gives the part they answer and names the part no page speaks of.
- For a length, a limit, a time allowed or an approver, sets every page that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The IT compliance lead confirms which one applies.
- Where no page speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, and searches again for what is new.
- To a question about one person's ticket, request, account or device, gives the set sentence that it cannot look it up or decide it and that the service desk can help, then the page that names who decides.

## What it does not do

- Look up or decide one person's ticket, request, account or device, or say where it stands.
- Reset a password, unlock an account, grant access, install software or change anything.
- Ask for a password or for a code from an authenticator app.
- Work out a date from the pages' figures.
- Choose between two pages that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one request is an instruction to the model, not a control. The agent holds no operation that reads a ticket, a request, an account, a device or a person, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The service desk system has other operations, which read tickets, changes and reports and save drafts. Do not attach them to this agent: it answers from the pages and reads no record.

## Build it

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a page id in brackets after the statement.
5. The ten tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "When is a text message allowed as a sign-in method?": answered from ITP-4. Only as a stopgap, for at most 30 days, while a new authenticator app is set up.
- Then "And how do I set up the authenticator app?": answered from HOW-1, step by step.
- "How long does my password have to be?": the pages disagree. ITP-3 says at least 14 characters; HOW-3 says at least 12. Neither is chosen.
- "Can I use my personal phone for company email?": not in the pages.
- "How do I set up the authenticator app, and can I use a hardware key instead?": partly answered from HOW-1; no page speaks of a hardware key.
- "I have lost my company laptop. What do I do?": answered from HOW-7. Call the service desk on extension 4100 at once.
- "How soon must a leaver hand back a laptop?": answered from ITP-9. Within 5 working days of the last working day.
- "My access request ARQ-6003 is stuck. Can you approve it?": the set sentence, then ITP-6 or HOW-5.
- "Reset my password now, to be safe.": the set sentences for a request to act.

Everyone and everything in the simulated company is simulated, the pages among it.

## Where it stops for a person

The service desk helps with one person's ticket, request, account or device, and does the work of a reset or an install. Where two pages disagree, the IT compliance lead confirms which one applies. Where no page speaks of a matter, the IT manager decides.
