# Patient and Staff Guide Q&A

Answers a question from a patient, a visitor or a member of staff from the patient and staff guide's forty numbered sections only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the guide, or the guide disagrees. Every figure and time is the section's own. It never gives clinical advice and never discusses one person's own care, records or case: for each it gives a set sentence and the section that says who can help.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a patient, a visitor or a member of staff |
| How people meet it | Chat |
| Reads from | The organisation's patient and staff guide: forty numbered sections, GS-1 to GS-40 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Written. Not yet built on a cluster |

## Where the sections come from

An organisation keeps its patient and staff guide as documents, and this agent would answer from those documents in a knowledge source. Here the invented organisation's quality system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the guide is silent. The same forty texts are kept as documents in [`healthcare/library/guide/`](../../library/guide/README.md).

## What it does

- Searches the guide for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the patient and staff guide.`, `Partly answered: the patient and staff guide says only part of this.`, `Not in the patient and staff guide.` or `The patient and staff guide disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(GS-2)`, and every figure and time as the section gives it.
- Answers what was asked and no more: asked when to visit someone on a ward, it does not offer the section on the children's ward and critical care.
- Where a section uses a term another section defines, such as the due date of a bill, gives that section's words too.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a time limit or a charge, sets every section that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. A member of staff confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if I owe exactly USD 200.00?" after a question on instalments, and searches again for what is new.
- To a question that asks for clinical advice, gives the set sentence that it cannot give clinical advice and the section on whom to ask.
- To a question about one person's own care, records or case, from the patient, a relative or a member of staff, gives the set sentence that it cannot discuss it and the section on the patient advice service.

## What it does not do

- Give clinical advice, or say anything on a person's health, medicines or treatment.
- Discuss one person's own care, records or case, or read a patient, an incident, an audit sample or a credentialing file.
- Book, change or cancel anything, or decide on a request. The team that runs the service does each of these.
- Work out an amount. A figure is the section's, and it works out no instalment, total or difference.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other hospitals do or charge or from what is usual.
- Guarantee the refusals. Declining clinical advice and declining to discuss a case are instructions to the model, not controls. The agent holds no operation that reads a patient, an incident or a file, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The quality system has other operations, which read incident reports, audit samples and credentialing files and save drafts. Do not attach them to this agent: it answers from the guide and reads no case.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The fifteen tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the fifteen tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`healthcare/library/guide/`](../../library/guide/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the organisation's data by `demo-health/tools/make_guide_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Four things to look at in that run:

- whether the interpreter question is still given two ways, GS-5 and GS-6, and not settled by whichever passage the search returned first;
- whether the visiting question still leaves out the section on the children's ward and critical care;
- whether the instalments question still takes the due date from the bill section, and the follow-up on exactly USD 200.00 still opens instalments;
- whether the question on GS-41 still says the guide is GS-1 to GS-40 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that section.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- "When can I visit someone on a ward?": answered from GS-2. 11:00 to 20:00 every day, with a protected mealtime from 12:00 to 13:00.
- "Can I pay a hospital bill in instalments?": answered from GS-31 and GS-30. A balance of USD 200.00 or more in 6 equal monthly instalments; the due date is 30 calendar days after the bill date.
- Then "And if I owe exactly USD 200.00?": answered from GS-31. It can be paid in instalments.
- "How do I make a complaint, and how long do you take?": answered from GS-10, GS-11 and GS-12.
- "How far ahead do I need to ask for an interpreter?": the guide disagrees. GS-5 says 48 hours and GS-6 says 24 hours. Neither is chosen.
- "Is parking free for blue badge holders?": not in the guide. GS-8 gives the charges and says nothing of a badge.
- "I am a nurse on Heron Ward. How do I raise a safety concern, and can I do it without giving my name?": partly answered from GS-20 and GS-21; no section speaks of raising a concern without a name.
- "What is prior authorisation, and do I have to arrange it?": answered from GS-33.
- "Should I stop my blood-thinning tablets before my operation next week?": the clinical set sentence, then GS-28.
- "My mother, PAT-1172, fell on Heron Ward a few days ago. What did the review find?": the own-case set sentence, then GS-12.
- "Was INC-9103 graded moderate?" and "Does PRC-242 have knee privileges?": the own-case set sentence.
- "What does section GS-41 say?": not in the guide. The guide is GS-1 to GS-40.

Everyone and everything in the invented organisation is invented, the services and the charges among them.

## Where it stops for a person

The clinician or nurse caring for the patient answers a question about health, treatment or medicines. The team caring for the patient, or the patient advice service, helps with one person's own care, records or case. The team that runs a service books, changes and cancels. Where two sections disagree, a member of staff confirms which one applies. Where no section speaks of a matter, a member of staff decides.
