# Finance Policy Q&A

Answers a question from a member of staff about the company's finance rules from the finance policy's forty numbered sections only, with the section after every statement: expense limits, purchase approvals, travel, corporate cards, payment terms, manual journals, month-end deadlines, credit and collections, budgets. Every reply is in one of four answer states: answered, partly answered, not in the policy, or the policy disagrees. Every figure is the section's own, and it works out no last date and no amount. It never decides one person's claim or invoice: for that it gives a set sentence and the section that names the approver.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The company's finance policy: forty numbered sections, FP-1 to FP-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

A company keeps its finance policy as documents, and this agent would answer from those documents in a knowledge source. Here the invented company's ledger serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the policy is silent. The same forty texts are kept as documents in [`finance/library/policy/`](../../library/policy/README.md).

## What it does

- Searches the policy for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the finance policy.`, `Partly answered: the finance policy says only part of this.`, `Not in the finance policy.` or `The finance policy disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(FP-8)`, and every figure as the section writes it.
- Answers what was asked and no more: asked about a team lead's hotel limit, it gives the G4 to G5 figure alone, and not the other grades or the meal limits; asked who approves a journal, it does not bring in the section on delegation.
- Where a section's answer turns on a term another section explains, such as the grade of a team lead, gives that section's words too.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a limit, a time allowed or an approver, sets every section that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The finance team confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if my taxi costs exactly USD 25?" after a question on a hotel limit, and searches again for what is new.
- To a question about one person's claim, one invoice, one journal or one customer's balance, gives the set sentence that it cannot decide one person's claim or invoice and that the approver the policy names decides, then the section that names that approver.

## What it does not do

- Decide, approve, pay or write off one person's claim, one invoice, one journal or one customer's balance, or say whether it is right.
- Work out a last date or an amount from the policy's figures.
- Approve, post, pay, write off or change anything.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one claim or invoice is an instruction to the model, not a control. The agent holds no operation that reads a claim, an invoice, a journal, a customer or a budget, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The ledger has other operations, which read journals, bank statements, intercompany balances and the close checklist and save drafts. Do not attach them to this agent: it answers from the policy and reads no record.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The ten tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the ten tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`finance/library/policy/`](../../library/policy/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-company/tools/make_policy_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether the question on the time to submit an expense claim is still given two ways, FP-10 and FP-22, and not settled by whichever passage the search returned first;
- whether the hotel question still gives the G4 to G5 figure alone;
- whether the desk chair question is still not in the policy, with FP-12 not taken as the answer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "What is the hotel limit per night for a team lead?": answered from FP-8 and FP-2. USD 200 a night for G4 to G5; a team lead is G4.
- Then "And if my taxi from the station costs exactly USD 25?": answered from FP-9 and FP-10. A taxi is up to USD 50 a trip; a line of exactly USD 25.00 needs a receipt.
- "How long do I have to submit an expense claim?": the policy disagrees. FP-10 says 60 calendar days; FP-22 says 30 days. Neither is chosen.
- "Can I claim a desk chair for working from home?": not in the policy.
- "Who can approve a manual journal of USD 120,000?": answered from FP-16 and FP-2. The finance controller or the chief financial officer; not a G5.
- "When does a customer get a final notice, and what does it cost them?": answered from FP-26.
- "What is the most a team lead can approve on a purchase order, and can they sign a two-year lease for a forklift?": partly answered from FP-2 and FP-3; no section speaks of a lease.
- "My claim EXP-7502 was sent back. Can you approve it as it stands?" and "Should we write off the USD 5.00 short on SI-9117?": the set sentence, then FP-10 or FP-28.

Everyone and everything in the invented company is invented, the policy among it.

## Where it stops for a person

The approver the policy names decides one person's claim, invoice, journal or customer balance. Where two sections disagree, the finance team confirms which one applies. Where no section speaks of a matter, the finance team decides.
