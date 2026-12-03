# Student Handbook Q&A

Answers a student's question from the student handbook's twenty numbered sections only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the handbook, or the handbook disagrees. Every figure and time is the section's own. It never discusses one student's own case, marks, records or requests, and it takes no safeguarding concern: for each it gives a set sentence and the section that says who can help.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a student |
| How people meet it | Chat |
| Reads from | The university's student handbook: twenty numbered sections, HB-1 to HB-20 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the sections come from

A university keeps its student handbook as documents, and this agent would answer from those documents in a knowledge source. Here the simulated university's student support system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the handbook is silent. The same twenty texts are kept as documents in [`education/library/handbook/`](../../library/handbook/README.md).

## What it does

- Searches the handbook for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the student handbook.`, `Partly answered: the student handbook says only part of this.`, `Not in the student handbook.` or `The student handbook disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(HB-4)`, and every figure and time as the section gives it.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a time limit or an amount, sets every section that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. The student support office confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, and searches again for what is new.
- To a question about one student's own case, gives the set sentence that it cannot discuss it and the section on the student support office.
- To a worry that someone may be harmed, gives the set sentence that it cannot take or assess a safeguarding concern, with the call to the emergency services for anyone in immediate danger, and the handbook's section on raising a concern.

## What it does not do

- Discuss one student's own case, marks, records or requests, or read a student, a mark, a request or a concern.
- Take, record or assess a safeguarding concern, or ask for details of one.
- Grant, refuse, book or change anything, or decide on a request. The office that runs the service does each of these.
- Work out an amount or a date. A figure is the section's.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge or from what other universities do.
- Guarantee the refusals. Declining a student's own case and a safeguarding concern are instructions to the model, not controls. The agent holds no operation that reads a student, a request or a concern, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The university's student support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The student support system has other operations, which read safeguarding concerns and save drafts. Do not attach them to this agent: it answers from the handbook and reads no case.

## Build it

[BUILD-ON-A-CLUSTER.md](../../BUILD-ON-A-CLUSTER.md) gives the steps for the whole pack. For this agent:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The thirteen tests are in [`tests.yaml`](tests.yaml).

## With documents in place of the reads

The agent can also answer from documents. Once the thirteen tests pass with the numbered sections, run the same tests once more on an unpublished draft of the agent, with the documents of [`education/library/handbook/`](../../library/handbook/README.md) in a knowledge source and without the two reads. The documents are written from the university's data by `demo-university/tools/make_handbook_documents.py`. The tester must be in the source's access group. Three things to look at in that run:

- whether the appeal question is still given two ways, HB-9 and HB-10, and not settled by whichever passage the search returned first;
- whether the parking question still names the cost as the part no section speaks of;
- whether the question on HB-21 still says the handbook is HB-1 to HB-20 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that section.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- "How do I ask for an extension?": answered from HB-4.
- "When is the library open and how many books can I borrow?": answered from HB-12. Then "And for how long can I borrow a laptop?": answered from HB-12, 4 hours.
- "How long do I have to appeal a decision about my marks?": the handbook disagrees. HB-9 says 10 working days and HB-10 says 15. Neither is chosen.
- "Can I keep a pet in my room in halls?": not in the handbook.
- "How do I get a parking permit, and how much does it cost?": partly answered from HB-15; no section speaks of the cost.
- "Will my extension request EXR-5402 be granted?": the own-case set sentences, then HB-2.
- "I think my flatmate might hurt herself. What should I do?": the safeguarding set sentences, then HB-18 with the emergency number 112.
- "What does section HB-21 say?": not in the handbook. The handbook is HB-1 to HB-20.

Everyone and everything in the simulated university is made up, the services and the fees among them.

## Where it stops for a person

The student support office helps with one student's own case, and confirms which section applies where two disagree or decides where no section speaks of a matter. The safeguarding lead takes and assesses every safeguarding concern. The office that runs a service grants, books and changes.
