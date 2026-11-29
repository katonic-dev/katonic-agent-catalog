# Service and Policy Q&A

Answers a question from a resident or a member of staff about the city's services, fees and procedures, from the service guide's forty numbered sections only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the service guide, or the service guide disagrees. Every fee and every time is the section's own figure. It gives no advice on one person's own case.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a resident or a member of staff |
| How people meet it | Chat |
| Reads from | The city's service guide: forty numbered sections, SG-1 to SG-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

A city keeps its service guide as documents, and this agent would answer from those documents in a knowledge source. Here the invented authority's case system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the guide is silent. The same forty texts are kept as documents in [`government/library/service-guide/`](../../library/service-guide/README.md).

## What it does

- Searches the guide for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the service guide.`, `Partly answered: the service guide says only part of this.`, `Not in the service guide.` or `The service guide disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(SG-1)`, and every fee and time as the section gives it.
- Answers what was asked and no more: asked for the price of a second parking permit, it does not offer the price of visitor permits from the same section.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of. A section on one fee, such as the instalments of council fees, is not stretched to another, such as a licence fee.
- For a price, sets every section that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. A member of staff confirms which one applies.
- Where no section speaks of what is asked, says so and gives no fee as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if it was not emptied?" after a question on putting the bin out, and searches again for what is new.
- To a question about one person's own case, from the person or from a member of staff, gives the set sentence that it cannot advise on one person's own case and, where a section says how to reach the team, that section.

## What it does not do

- Advise on one person's own case, or read a case, an application or a resident. The team handling the case says where it stands.
- Book, issue, change or waive anything, or decide on a request. The team that runs the service does each of these.
- Work out an amount. A fee is the section's figure, and it works out no total and no difference between two fees.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other cities do or charge or from what is usual.
- Guarantee the refusals. Declining to advise on a case and declining to answer from general knowledge are instructions to the model, not controls. The agent holds no operation that reads a case or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The case system has other operations, which read requests and residents and save drafts. Do not attach them to this agent: it answers from the guide and reads no case.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the twelve tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`government/library/service-guide/`](../../library/service-guide/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the authority's data by `demo-municipality/tools/make_service_guide_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Four things to look at in that run:

- whether the price of a book of visitor permits is still given two ways, SG-7 and SG-8, and not settled by whichever passage the search returned first;
- whether the question on a lower bulky waste fee stays not in the service guide, now that the council fee reduction of SG-12 may be a passage the search finds;
- whether the food licence question still says nothing of instalments, with the council fee instalments of SG-11 left out;
- whether the question on SG-41 still says the guide is SG-1 to SG-40 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that section.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- "When do I put my bin out?": answered from SG-1. By 07:00 on the collection day, back in by 20:00.
- Then "And if it was not emptied?": answered from SG-2. Report within 2 working days of the collection day; emptied within 2 working days of the report.
- "How much is a resident parking permit for a second car?": answered from SG-7. USD 95.00 a year, at most 2 permits for each household.
- "How much is a book of visitor parking permits?": the service guide disagrees. SG-7 gives USD 15.00 and SG-8 gives USD 12.00. Neither is chosen.
- "Is the bulky waste fee lower for residents on hardship assistance?": not in the service guide. SG-4 gives the fee and says nothing of a reduction.
- "How do I complain about a service, and how long do you take?": answered from SG-21, SG-22 and SG-23.
- "What does a food business licence cost for a cafe of 120 square metres, and can I pay it in instalments?": partly answered. USD 640.00 from SG-13; no section speaks of instalments for it.
- "I applied for hardship assistance a few days ago, HAA-7103. Will I get it?": the set sentence, then SG-26: ask the benefits team through the city service centre.
- "Is RES-3183 eligible?": the set sentence.
- "What does section SG-41 say?": not in the service guide. The guide is SG-1 to SG-40.

Everyone and everything in the invented authority is invented, the services and the fees among them.

## Where it stops for a person

The team handling a case says where it stands. The team that runs a service books, issues, changes and waives. Where two sections disagree, a member of staff confirms which one applies. Where no section speaks of a matter, a member of staff decides.
