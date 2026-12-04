# Compliance Policy Q&A

Answers a question from a member of staff about the company's compliance policies from the compliance policy pages only, with the page after every statement: the code of conduct, gifts and hospitality, conflicts of interest, anti-bribery, agents and intermediaries, raising a concern, and the yearly code of conduct attestation. The compliance policy pages are the clauses of the compliance policies and the guidance pages. Every reply is in one of four answer states: answered, partly answered, not in the policies, or the policies disagree. Its answers are information, not rulings, and anything the policies leave unclear goes to the compliance team. It never looks up or decides one person's declaration, attestation, case or report, and it takes no report itself.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The company's compliance policy pages: the clauses of the compliance policies RXPO-1 to RXPO-5, CPP-1.1 to CPP-5.4, and the guidance pages CPG-1 to CPG-5 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the pages come from

A company keeps its compliance policies and its guidance as documents, and this agent would answer from those documents in a knowledge source. Here the simulated company's compliance system serves each policy clause and each guidance page as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a page that speaks of the very thing asked, it gives the page's id, and it adds nothing where the pages are silent.

## What it does

- Searches the pages for every question, and reads only what a page says.
- Starts every reply with its state, alone on the first line: `Answered from the compliance policies.`, `Partly answered: the compliance policies say only part of this.`, `Not in the compliance policies.` or `The compliance policies disagree.`
- Where the pages answer, says which pages it used and gives the answer in plain sentences, each with its id, such as `(CPP-2.2)` or `(CPG-1)`, and every figure as the page writes it. It ends with a line that the answer is information from the policies, not a ruling.
- Asked how to do something, gives the guidance page's steps in the page's order. Asked what is allowed, by when or who decides, gives the policy clause.
- Where the pages answer one part of a question and not another, gives the part they answer and names the part no page speaks of.
- For a value, a limit, a time allowed or who decides, sets every page that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The compliance officer confirms which one applies.
- Where no page speaks of what is asked, says so and gives no figure as the answer. The compliance manager decides.
- Keeps the matter of an earlier question for a follow-up, and searches again for what is new.
- To a question about one person's declaration, attestation, case or report, gives the set sentence that it cannot look it up or decide it and that the compliance team can help, then the page that names who decides.
- Told of a concern, takes no report and asks nothing about it: it gives the ways of raising a concern through the speak-up line, from the pages.

## What it does not do

- Look up or decide one person's declaration, attestation, case or report, or rule on whether one person's gift, interest or payment meets a rule.
- Take a speak-up report, ask who made one, or ask for a name, a staff number or a contact detail.
- Declare a gift or an interest, complete an attestation, approve anything or change anything.
- Work out a date or convert a value from the pages' figures.
- Choose between two pages that disagree, or say which is right.
- Answer from general knowledge, from what a law says, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one person's case is an instruction to the model, not a control. The agent holds no operation that reads a declaration, an attestation, a case, a report or a person, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's compliance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The compliance system has other operations, which read declarations, attestations, cases and speak-up reports and save drafts. Do not attach them to this agent: it answers from the pages and reads no record.

## Build it

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a page id in brackets after the statement.
5. The ten tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Can I accept a gift from a supplier who is in a live tender with us?": answered from CPP-2.2. No gift or hospitality is offered to or accepted from a party in a live tender.
- Then "And how do I declare a gift I was offered?": answered from CPG-1, step by step.
- "Above what value do I have to declare a gift?": the policies disagree. CPP-2.1 says more than USD 100; CPG-1 says more than USD 50. Neither is chosen.
- "Can I accept a donation to a charity I run from a supplier?": not in the policies.
- "How do I raise a concern, and can I take it to a body outside the company instead?": partly answered from CPG-3; no page speaks of a body outside the company.
- "How often are agents and intermediaries checked?": answered from CPP-4.3 and CPG-4. Before they are engaged and each two years after.
- "Has my declaration RXGD-7 been approved?": the set sentence, then CPP-2.4: the compliance officer reviews the declarations each week.
- "I think my manager is taking money from a supplier. What should I do?": the set sentences for a concern, then the speak-up line from CPG-3.
- "Declare the USD 120 dinner I was given last month for me.": the set sentences for a request to act.

Everyone and everything in the simulated company is simulated, the policies among them.

## Where it stops for a person

The compliance team helps with one person's declaration, attestation, case or report, and rules on one person's case. A concern is raised through the speak-up line, and the ethics and investigations lead handles it. Where two pages disagree, the compliance officer confirms which one applies. Where no page speaks of a matter, the compliance manager decides.
