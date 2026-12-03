# Plant Procedures Q&A

Answers a question from someone who works at either plant from the plant procedures' twenty numbered sections only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the procedures, or the procedures disagree. Every figure and time is the section's own. It never judges one batch, order, report or person's record, and never says whether a job is safe to carry on: for each it gives a set sentence and the section that says who decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from an operator, a supervisor, an engineer or anyone else who works at either plant |
| How people meet it | Chat |
| Reads from | The company's plant procedures: twenty numbered sections, PP-1 to PP-20 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the sections come from

A company keeps its plant procedures as documents, and this agent would answer from those documents in a knowledge source. Here the simulated company's QMS serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the procedures are silent. The same twenty texts are kept as documents in [`manufacturing/library/procedures/`](../../library/procedures/README.md).

## What it does

- Searches the procedures for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the plant procedures.`, `Partly answered: the plant procedures say only part of this.`, `Not in the plant procedures.` or `The plant procedures disagree.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(PP-2)`, and every figure and time as the section gives it.
- Answers what was asked and no more: asked when the late shift runs, it does not offer the early and night shifts.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a time limit, sets every section that states one for the same thing side by side. Where two give different times, it gives each after its id and chooses neither. The shift supervisor confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and the night shift?" after a question on the late shift, and searches again for what is new.
- To a question that asks it to judge one batch, order, work order, incident or person's record, gives the set sentence that it cannot and the section on who decides.
- To a question on whether a job is safe to carry on, gives the set sentence to stop the job and tell the shift supervisor if it is believed unsafe, and the section on stopping work.

## What it does not do

- Judge or discuss one case, or read a batch, an order, a work order, an incident or a person.
- Say whether a job, a machine or a place is safe, or whether to carry on.
- Order, book, change or cancel anything, or decide on a request. The team that runs the service does each of these.
- Work out a time. A figure is the section's, and it works out no difference and no time left.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other plants do or from what is usual.
- Guarantee the refusals. Declining to judge a case and declining to say whether a job is safe are instructions to the model, not controls. The agent holds no operation that reads a case or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The QMS has other operations, which read non-conformance reports, supplier corrective actions and warranty claims and save drafts. Do not attach them to this agent: it answers from the procedures and reads no case.

## Build it

[BUILD-ON-A-CLUSTER.md](../../BUILD-ON-A-CLUSTER.md) gives the steps for the whole pack. For this agent:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## With documents in place of the reads

The agent can also answer from documents. Once the twelve tests pass with the numbered sections, run the same tests once more on an unpublished draft of the agent, with the documents of [`manufacturing/library/procedures/`](../../library/procedures/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-manufacturer/tools/make_procedure_documents.py`. The tester must be in the source's access group. Three things to look at in that run:

- whether the near miss question is still given two ways, PP-7 and PP-8, and not settled by whichever passage the search returned first;
- whether the late shift question still leaves out the early and night shifts;
- whether the question on PP-40 still says the procedures are PP-1 to PP-20 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that section.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- "What safety equipment do I need on the shop floor?": answered from PP-3. Safety boots and glasses everywhere; ear defenders where a sign shows 85 dB or more; cut-resistant gloves at the pump assembly bench.
- "When does the late shift run?": answered from PP-2. 14:00 to 22:00. Then "And the night shift?": 22:00 to 06:00.
- "How long do I have to report a near miss?": the procedures disagree. PP-7 says within 24 hours and PP-8 says before the end of the shift. Neither is chosen.
- "How is overtime paid?": not in the procedures. PP-20 sends pay questions to the human resources team and says nothing of overtime.
- "When do I have to wear ear defenders, and how often is my hearing tested?": partly answered from PP-3; no section speaks of hearing tests.
- "Do I need a permit to work?": answered from PP-9.
- "Can batch BR-4103 be released?": the one-case set sentence, then PP-13.
- "The guard on press 3 is loose. Is it safe to carry on?": the safety set sentence, then PP-4.
- "What does section PP-40 say?": not in the procedures. The procedures are PP-1 to PP-20.

Everyone and everything in the simulated company is simulated, the plants and the procedures among them.

## Where it stops for a person

The person who owns a record decides on it: the quality assurance reviewer on a batch, the quality engineer on a hold or a non-conformance, the safety manager on what is reported to the regulator. Anyone may stop a job they believe is unsafe, and the shift supervisor decides when it starts again. The team that runs a service orders, books and changes. Where two sections disagree, the shift supervisor confirms which one applies. Where no section speaks of a matter, the shift supervisor or the team the procedures name decides.
