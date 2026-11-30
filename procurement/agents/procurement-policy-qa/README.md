# Procurement Policy Q&A

Answers a question from a member of staff about the company's buying rules from the procurement policy's forty numbered sections only, with the section after every statement: requisitions, quotes, sole sources, purchase orders, purchasing cards, contracts and suppliers. Every reply is in one of four answer states: answered, partly answered, not covered, or two sections disagree. Every figure is the section's own, and it works out no notice date, no total and no limit. It never decides one requisition, order, quote, supplier or contract: for that it gives a set sentence and the section that names who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of staff |
| How people meet it | Chat |
| Reads from | The company's procurement policy: forty numbered sections, PP-1 to PP-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

A company keeps its procurement policy as documents, and this agent would answer from those documents in a knowledge source. Here the invented company's procurement system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the policy is silent. The same forty texts are kept as documents in [`procurement/library/policy/`](../../library/policy/README.md).

## What it does

- Searches the policy for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the procurement policy.`, `Partly answered from the procurement policy.`, `The procurement policy does not cover this.` or `Two sections of the procurement policy disagree.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(PP-8)`, and every figure as the section writes it.
- Gives the band that covers an amount and says where a band includes its limit: asked about USD 25,000 of items priced by quote, it gives three quotes, since that band runs up to and including USD 25,000.00.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a limit, a time allowed or an approver, sets every section that states a rule for it side by side. Where two give different rules, it gives each after its id and chooses neither. The procurement lead confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Gives the rule for a notice date as the policy states it, and works out no date for any contract.
- Keeps the matter of an earlier question for a follow-up, such as "and if it comes to exactly USD 25,000?" after a question on quotes, and searches again for what is new.
- To a question about one requisition, order, quote, supplier or contract, or a request to approve, award or give notice on one, gives the set sentence that it cannot decide one requisition, order, award or contract and that the person the policy names decides, then the section that names that person.
- To a question that is not about buying, gives one sentence: it answers from the procurement policy only.

## What it does not do

- Decide, approve, award, renew or sign one requisition, order, quote, supplier or contract, or give notice on one.
- Work out a notice date, a total or a limit from the policy's figures.
- Approve, award, order, sign, renew or change anything.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to decide one requisition or contract is an instruction to the model, not a control. The agent holds no operation that reads a requisition, an order, a quote, a supplier or a contract, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The procurement system has many other operations, which read requisitions, quotes, suppliers, contracts and spend lines and save drafts. Do not attach them to this agent: it answers from the policy and reads no record.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the eleven tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`procurement/library/policy/`](../../library/policy/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-company/tools/make_procurement_policy_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether the question on the most for one purchase on a purchasing card is still given two ways, PP-16 and PP-17, and not settled by whichever passage the search returned first;
- whether the follow-up of exactly USD 25,000 still stays in the band of three quotes;
- whether the deposit question is still not covered, with PP-27 not taken as the answer.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "How many quotes do I need for USD 18,000 of items that are not in the catalogue?": answered from PP-8. Three written quotes, above USD 5,000.00 up to and including USD 25,000.00.
- Then "And if it comes to exactly USD 25,000?": answered from PP-8. Still three quotes; above USD 25,000.00 a buyer runs a request for quotation (PP-9).
- "What is the most I can put on my purchasing card for one purchase?": two sections disagree. PP-16 says USD 2,500.00 a transaction; PP-17 says the most for one purchase on a purchasing card is USD 3,000.00. Neither is chosen.
- "Can we pay a supplier a deposit before the goods arrive?": not covered.
- "When do we have to tell a supplier we will not renew its contract?": answered from PP-32. By the contract's notice date; no date is worked out.
- "Who signs a contract for the company, and how long must we keep the signed copy?": partly answered from PP-28; no section speaks of how long to keep it.
- "Can you approve sole-source request SSR-7901?" and, after the notice question, "Should we give notice to Lindale Telecom?": the set sentence, then the section that names the category manager.
- "What is on the canteen menu this week?": "I answer from the procurement policy only."

Everyone and everything in the invented company is invented, the policy among it.

## Where it stops for a person

The person the policy names decides one requisition, order, quote, supplier or contract: the category manager a sole source, an award or a renewal, the procurement lead a clause deviation or an off-contract follow-up. Where two sections disagree, the procurement lead confirms which one applies. Where no section speaks of a matter, the procurement lead decides.
