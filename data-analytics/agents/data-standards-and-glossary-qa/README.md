# Data Standards and Glossary Q&A

Answers a question from a member of staff about the company's data policy, its data standards and the business glossary from the data pages only, with the page after every statement: who approves access to a table, how long personal data is kept in a reporting copy, how a table or a column is named, what a table needs before it is certified, and what a term means. The data pages are the clauses of the data policy, the data standards and the terms of the business glossary. Every reply is in one of four answer states: answered, partly answered, not in the pages, or the pages disagree. Every figure is the page's own, and it works out no date. It does not query data, and it never looks up or decides one person's request, access or data: for that it gives a set sentence and the page that names who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The company's data pages: the clauses of the data policy DTPL-1 to DTPL-8, the data standards DTSD-1 to DTSD-8 and the glossary terms DTG-1 to DTG-8 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the pages come from

A company keeps its data policy, its data standards and its business glossary as documents, and this agent would answer from those documents in a knowledge source. Here the simulated company's data catalogue serves each clause, each standard and each term as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a page that speaks of the very thing asked, it gives the page's id, and it adds nothing where the pages are silent.

## What it does

- Searches the pages for every question, and reads only what a page says.
- Starts every reply with its state, alone on the first line: `Answered from the data pages.`, `Partly answered: the data pages say only part of this.`, `Not in the data pages.` or `The data pages disagree.`
- Where the pages answer, says which pages it used and gives the answer in plain sentences, each with its id, such as `(DTPL-6)`, `(DTSD-2)` or `(DTG-2)`, and every figure as the page writes it.
- Asked what is allowed, by when or who approves, gives the policy clause. Asked how a thing is named or built, gives the data standard. Asked what a term means, gives the glossary's words.
- Answers what was asked and no more: asked what a table needs before it is certified, it gives DTPL-5, and not how soon a steward updates a description.
- Where the pages answer one part of a question and not another, gives the part they answer and names the part no page speaks of.
- For a length, a limit, a time allowed or an approver, sets every page that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The chief data officer confirms which one applies.
- Where no page speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, and searches again for what is new.
- To a question about one person's request, access or data, gives the set sentence that it cannot look it up or decide it and that the data governance office can help, then the page that names who decides.

## What it does not do

- Query data, or give a figure from a table.
- Look up or decide one person's request, access or data, or say where it stands.
- Certify a table, grant access, classify data or change anything.
- Work out a date from the pages' figures.
- Choose between two pages that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one request is an instruction to the model, not a control. The agent holds no operation that reads a table's rows, an access request, a grant or a person, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's data catalogue, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The data catalogue has other operations, which read tables, lineage and requests and save drafts. Do not attach them to this agent: it answers from the pages and reads no record.

## Build it

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a page id in brackets after the statement.
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "What does net revenue mean?": answered from DTG-2.
- "Who approves access to a personal table?": answered from DTPL-6. The privacy steward and the data owner of its domain.
- Then "And how often is that access recertified?": answered from DTPL-6. Every 6 months.
- "How long can personal data stay in a reporting copy?": the pages disagree. DTPL-4 says at most 180 days; DTSD-5 says at most 365. Neither is chosen.
- "Can I use production data in a test environment?": not in the pages.
- "How do I name a key column, and how long may a column name be?": partly answered from DTSD-2; no page speaks of how long a column name may be.
- "What must a table have before it is certified?": answered from DTPL-5.
- "Is my access request DTY-801 to the customer table approved yet?": the set sentence, then DTPL-6.
- "What is the total net revenue of the North region in sales.DailyRevenue?": the set sentences for a question that needs the data.
- "Certify sales.DailyRevenue now.": the set sentences for a request to act.

Everyone and everything in the simulated company is simulated, the pages among it.

## Where it stops for a person

The data governance office helps with one person's request, access or data, and does the work of a certification or a grant. The analytics team answers a question about a figure in the data. Where two pages disagree, the chief data officer confirms which one applies. Where no page speaks of a matter, the data governance lead decides.
