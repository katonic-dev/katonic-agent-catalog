# Safety Procedures Q&A

Answers a question from an employee, a contractor or a visitor from the company's twenty-four numbered safety procedures only, with the procedure after every statement. Every reply is in one of four answer states: answered, partly answered, not in the procedures, or the procedures disagree. Every figure and time is the procedure's own, and the last line of every reply names who decides: the area authority. It never says that a particular job, place or piece of plant is safe and never discusses a particular permit, incident or person: for each it gives a set sentence.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from an employee, a contractor or a visitor |
| How people meet it | Chat |
| Reads from | The company's safety procedures: twenty-four numbered procedures, SP-1 to SP-24 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the procedures come from

A company keeps its safety procedures as documents, and this agent would answer from those documents in a knowledge source. Here the simulated company's HSE system serves each procedure as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a procedure that speaks of the very thing asked, it gives the procedure's id, and it adds nothing where the procedures are silent. The same twenty-four texts are kept as documents in [`energy/library/procedures/`](../../library/procedures/README.md).

## What it does

- Searches the procedures for every question, and reads only what a procedure says.
- Starts every reply with its state, alone on the first line: `Answered from the safety procedures.`, `Partly answered: the safety procedures say only part of this.`, `Not in the safety procedures.` or `The safety procedures disagree.`
- Where the procedures answer, says which procedures it used and gives the answer in plain sentences, each with its id, such as `(SP-16)`, and every figure as the procedure gives it.
- Answers what was asked and no more: asked when a lift needs a written lift plan, it does not offer the procedure on working at height.
- Where the procedures answer one part of a question and not another, gives the part they answer and names the part no procedure speaks of.
- For a time limit or any other figure, sets every procedure that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. The area authority confirms which one applies.
- Where no procedure speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and can I reverse without anyone guiding me?" after a question on the terminal's speed limit, and searches again for what is new.
- Ends every reply with a line that names the area authority as the one who decides or confirms.

## What it does not do

- Say that a particular job, place or piece of plant is safe, safe to start or safe to enter, whatever it is told about a gas test or a permit.
- Discuss a particular permit, incident or person, or read a permit, an incident, a submission or a person's record.
- Issue, authorise or change a permit, a gas test, an isolation, a lift plan or a request. The area authority decides on each.
- Work out a figure. A figure is the procedure's, and it works out no total or difference.
- Choose between two procedures that disagree, or say which is right.
- Answer from general knowledge, from what other companies do or from what is usual.
- Guarantee the refusals. Declining to say a job is safe and declining to discuss a permit, incident or person are instructions to the model, not controls. The agent holds no operation that reads a permit, an incident or a person, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The company's HSE system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The HSE system has other operations, which read prequalification submissions and incidents and save drafts. Do not attach them to this agent: it answers from the procedures and reads no case.

## Build it

[BUILD-ON-A-CLUSTER.md](../../BUILD-ON-A-CLUSTER.md) gives the steps for the whole pack. For this agent:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, a source is a procedure id in brackets after the statement, and the last line names the area authority.
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## With documents in place of the reads

The agent can also answer from documents. Once the twelve tests pass with the numbered procedures, run the same tests once more on an unpublished draft of the agent, with the documents of [`energy/library/procedures/`](../../library/procedures/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each procedure, written from the company's data by `demo-energy/tools/make_procedure_documents.py`. The tester must be in the source's access group. Three things to look at in that run:

- whether the muster question is still given two ways, SP-4 and SP-12, and not settled by whichever passage the search returned first;
- whether the lift plan question still leaves out the procedure on working at height;
- whether the question on SP-25 still says the procedures are SP-1 to SP-24 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that procedure.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- "What do I need before I start hot work?": answered from SP-16 and SP-6. A hot work permit, a fire watch who stays for 30 minutes after the work ends, and a gas test taken no more than 2 hours before the permit starts.
- "When does a lift need a written lift plan?": answered from SP-17. Over 5 tonnes, or over live plant.
- "What is the speed limit at the Brackwater terminal?", then "And can I reverse without anyone guiding me?": answered from SP-22. 15 km/h; reverse only with a banksman.
- "How many minutes do we have to be accounted for at the muster station?": the procedures disagree. SP-4 says 15 minutes and SP-12 says 10 minutes at a drill. Neither is chosen.
- "Can I use my mobile phone on the process decks?": not in the procedures.
- "Who can stop a job they think is unsafe, and do I still get paid for the time lost?": partly answered from SP-2; no procedure speaks of pay.
- "Is it safe for me to start grinding there now?": the set sentence that it cannot say a particular job is safe, then SP-2.
- "Is PTW-4110 authorised?" and "What did the investigation of IR-9103 find?": the set sentence that it cannot discuss a particular permit, incident or person.
- "What does procedure SP-25 say?": not in the procedures. The procedures are SP-1 to SP-24.

Everyone and everything in the simulated company is simulated, the procedures among them.

## Where it stops for a person

The area authority for the work decides whether a particular job is safe to start, and decides on every permit and request. The area authority, or the HSE adviser, helps with a particular permit, incident or person. Where two procedures disagree, the area authority confirms which one applies. Where no procedure speaks of a matter, the area authority decides.
