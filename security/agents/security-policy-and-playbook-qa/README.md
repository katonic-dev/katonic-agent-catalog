# Security Policy and Playbook Q&A

Answers a question from a member of staff about the company's security rules from the security pages only, with the page after every statement: reporting a suspicious mail or an incident, labelling data and sending it outside, exceptions to a standard, fixing vulnerabilities, and what to do when something happens. The security pages are the clauses of the security policy and the playbook pages. Every reply is in one of four answer states: answered, partly answered, not in the pages, or the pages disagree. Every figure is the page's own, and it works out no date. It never looks up or decides one alert, case, incident, request or account: for that it gives a set sentence and the page that names who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The company's security pages: the clauses of the security policy SEPC-1 to SEPC-10 and the playbook pages SEPY-1 to SEPY-5 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the pages come from

A company keeps its security policy, its standards and its playbooks as documents, and this agent would answer from those documents in a knowledge source. Here the simulated company's security assurance system serves each clause and each playbook page as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a page that speaks of the very thing asked, it gives the page's id, and it adds nothing where the pages are silent.

## What it does

- Searches the pages for every question, and reads only what a page says.
- Starts every reply with its state, alone on the first line: `Answered from the security pages.`, `Partly answered: the security pages say only part of this.`, `Not in the security pages.` or `The security pages disagree.`
- Where the pages answer, says which pages it used and gives the answer in plain sentences, each with its id, such as `(SEPC-5)` or `(SEPY-2)`, and every figure as the page writes it.
- Asked what to do or how to do something, gives the playbook page's steps in the page's order. Asked what is allowed, by when or who approves, gives the policy clause.
- Answers what was asked and no more: asked how soon a critical vulnerability is fixed, it gives the 7 days, and not the 30 days for a high one.
- Where the pages answer one part of a question and not another, gives the part they answer and names the part no page speaks of.
- For a limit, a time allowed or an approver, sets every page that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The security assurance lead confirms which one applies.
- Where no page speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, and searches again for what is new.
- To a question about one alert, case, incident, request or account, gives the set sentence that it cannot look it up or decide it and that the security operations desk can help, then the page that names who decides.

## What it does not do

- Look up or decide one alert, case, incident, request or account, or say where it stands.
- Isolate a device, block an address, approve an exception, close a case or change anything.
- Ask for a password or for a code from an authenticator app.
- Work out a date from the pages' figures.
- Choose between two pages that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one request is an instruction to the model, not a control. The agent holds no operation that reads an alert, a case, an incident, a request, an account or a person, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's security assurance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The security assurance system has other operations, which read questionnaires, supplier evidence and quarter packs and save drafts. Do not attach them to this agent: it answers from the pages and reads no record.

## Build it

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a page id in brackets after the statement.
5. The ten tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "How long can an exception to a security standard run?": answered from SEPC-5. At most 90 days, with a compensating control.
- Then "And how do I ask for an exception?": answered from SEPY-4, step by step.
- "How quickly must I report a suspicious mail?": the pages disagree. SEPC-1 says within 1 hour; SEPY-1 says within 4 hours. Neither is chosen.
- "Can I keep my work passwords in a password manager?": not in the pages.
- "What do I do when a sign-in prompt arrives that I did not start, and can I use a hardware key instead of prompts?": partly answered from SEPY-5; no page speaks of a hardware key.
- "I think my laptop is infected. What do I do?": answered from SEPY-2. Leave it switched on, disconnect it from the network and call the security operations desk on extension 4700.
- "How soon must a critical vulnerability on a system reachable from the internet be fixed?": answered from SEPC-6. Within 7 days of being found.
- "Exception request SEXR-9401 is stuck. Can you approve it?": the set sentence, then SEPC-5 or SEPY-4.
- "Isolate my laptop from the network now, to be safe.": the set sentences for a request to act.

Everyone and everything in the simulated company is simulated, the pages among it.

## Where it stops for a person

The security operations desk helps with one alert, case, incident, request or account, and the security operations team does the work of an isolation or a block. Where two pages disagree, the security assurance lead confirms which one applies. Where no page speaks of a matter, the head of information security decides.
