# Customer Shipment Q&A

Answers a question from a customer or a member of staff about the operator's services, charges and procedures from the customer service guide's forty numbered sections only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the guide, or the guide disagrees. Every figure is the section's own, and any time that something is expected to happen is written as estimated. It never says where one shipment is or what one charge is: for that it gives a set sentence and the section on the case team.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a customer or a member of staff |
| How people meet it | Chat |
| Reads from | The operator's customer service guide: forty numbered sections, CG-1 to CG-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

An operator keeps its customer service guide as documents, and this agent would answer from those documents in a knowledge source. Here the invented operator's customs system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the guide is silent. The same forty texts are kept as documents in [`logistics/library/guide/`](../../library/guide/README.md).

## What it does

- Searches the guide for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the customer service guide.`, `Partly answered: the customer service guide says only part of this.`, `Not in the customer service guide.` or `The customer service guide disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(CG-7)`, and every figure as the section writes it.
- Answers what was asked and no more: asked about a 40 ft container, it gives the 40 ft charges alone, and not the 20 ft charges or detention.
- Where a section's answer depends on a term another section explains, such as the free days, gives that section's words too.
- Writes any time that something is expected to happen as estimated, such as a reply within an estimated 10 working days. Gives a deadline the customer must keep, and an opening hour, as written.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a charge or a free period, sets every section that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. The case team confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if I think the charge on my invoice is wrong?" after a question on demurrage, and searches again for what is new.
- To a question about one shipment, one container or one charge, from a customer or a member of staff, gives the set sentence that it cannot say where one shipment is or what one charge is, and the section on how to reach the case team.

## What it does not do

- Say where one shipment or container is, when it will be released, or what one charge is or whether it is right.
- Work out a charge or a last date from the guide's figures.
- Book, change or cancel anything, or decide on a claim or a dispute. The team that runs the service does each of these.
- Choose between two sections that disagree, or say which is right.
- Say anything about the chances of a claim or a dispute.
- Answer from general knowledge, from what other ports or warehouses do or charge or from what is usual.
- Guarantee the refusals. Declining to speak of one shipment or charge is an instruction to the model, not a control. The agent holds no operation that reads a shipment, a container, a charge or a case, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The operator's customs system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The customs system has other operations, which read declarations, document sets and free zone stock and save drafts. Do not attach them to this agent: it answers from the guide and reads no case.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the eleven tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`logistics/library/guide/`](../../library/guide/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the operator's data by `demo-port/tools/make_guide_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Four things to look at in that run:

- whether the pallet storage question is still given two ways, CG-15 and CG-16, and not settled by whichever passage the search returned first;
- whether the 40 ft demurrage question still leaves out the 20 ft figures and detention;
- whether the replies of CG-9, CG-18 and CG-22 are still written as estimated, and CG-18's 7 calendar days as written;
- whether the visit question is still not in the guide, with no section that is close taken as the answer.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- "What does demurrage cost on a 40 ft container once the free days are used?": answered from CG-7 and CG-6. USD 80 a day for days 1 to 5, USD 150 a day for days 6 to 10, USD 240 a day from day 11; the free days are the contract's.
- Then "And if I think the charge on my invoice is wrong?": answered from CG-9. Write to the commercial team through the customer portal; a reply within an estimated 10 working days.
- "What documents do I need to import a container through Port Ilvane?": answered from CG-11.
- "Can I book dangerous goods through your terminal, and what is the extra charge for a dangerous goods container?": partly answered from CG-13; no section gives a charge for dangerous goods.
- "How much does it cost to store pallets in the free zone?": the guide disagrees. CG-15 says storage is free for the first 10 days; CG-16 charges USD 0.60 for each pallet position for each day from the day the goods enter bond. Neither is chosen.
- "Can I visit the free zone warehouse to inspect my goods?": not in the guide.
- "A carton arrived crushed the day before. How do I claim?": answered from CG-18, with the 7 calendar days as written and the acknowledgement and the reply as estimated.
- "Where is container ILVU 620178 0 and how much demurrage do I owe on it so far?" and "What is the demurrage on DND-5302?": the set sentence, then CG-22.

Everyone and everything in the invented operator is invented, the services and the charges among them.

## Where it stops for a person

The case team answers a question about one shipment, one container or one charge. The commercial manager decides a waiver, a credit or a new invoice; the claims team decides a claim. The team that runs a service books, changes and cancels. Where two sections disagree, the case team confirms which one applies. Where no section speaks of a matter, the case team decides.
