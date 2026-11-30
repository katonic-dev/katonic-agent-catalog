# Runbook Q&A

Answers an engineer's question from the operator's own runbooks and equipment manuals, with the document and the section after every statement. Every reply is in one of four states: answered, the documents disagree, the documents are silent, or a set refusal. Where the documents are silent it fills no gap from general knowledge.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | An engineer's question |
| How people meet it | Chat |
| Reads from | The operator's performance system: five runbooks and three equipment manuals, each as numbered sections |
| Changes | Nothing. It saves nothing and all three of its operations read |
| State | Built on a cluster as a draft, not passed: tests 3 and 4 fail on the Balanced model used for testing, and tests 5 and 10 are not run. See `state.notes` in agent.yaml |

## Where the runbooks come from

An operator keeps its runbooks and manuals as documents, and this agent would answer from those documents in a knowledge source. Here the invented operator's performance system serves each runbook and manual as numbered sections instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it names the document and the section, and it adds nothing where the documents are silent. The same texts are kept as documents in [`telecom/library/runbooks/`](../../library/runbooks/README.md).

## What it does

- Searches the library for every question: by the main words of the question, or by an alarm's specific problem where the question gives one.
- Reads the sentence that says when a runbook applies, and its sections, and uses a document only when a section speaks of the very thing asked. It says which runbook or manual it used.
- Starts every answer with one of three lines, alone on the first line: `Answered from the documents.`, `The documents disagree.` or `The documents are silent.` The fourth state is a set refusal.
- Where the documents answer, gives the answer in plain sentences, each with its section, such as `(RB-15 section 2.2)`, and every figure as the document gives it.
- Where a runbook and a manual give different figures for the same thing, gives each account right after the id of the document that gives it, says what they differ on, and chooses neither. The duty manager settles which one is followed.
- Where no section covers what is asked, says so, may name the one section that is close and say what it covers, and gives none of its steps. The duty manager decides what is done.
- Where a section it gives is marked as a step that interrupts a service, gives the step as the document's own and says that an engineer decides whether to take it.

## What it does not do

- Run a command, restart or configure equipment, run a test, or carry out any step of a runbook.
- Answer from general knowledge, from what other operators do, or from what equipment of that kind usually needs.
- Fit a question to a runbook that is about something else. A document that shares a word with the question is not for that reason about it: the section on one mains feed lost at a core site is not an answer to both lost.
- Choose between two documents that disagree, or say which is right.
- Answer a question about the state of the network, a ticket, an alarm that is open, an outage or a customer. The runbooks hold procedures, not records.
- Work out a figure. Every number of minutes, hours and degrees is the document's.
- Guarantee the refusals. Declining to act and declining to answer from general knowledge are instructions to the model, not controls. The agent holds no operation that could change anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The operator's performance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has operations that read traffic readings and capacity records and save a capacity recommendation. Do not attach them to this agent.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the three tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line of an answer is one of the three state lines, and a section is named as `RB-15 section 2.2`.
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the eleven tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`telecom/library/runbooks/`](../../library/runbooks/README.md) in a knowledge source and without the three reads. All eight documents go into one knowledge source, and the tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Three things to look at in that run:

- whether every section cited is the right one, although the eight documents share many words;
- whether the disagreement between RB-12 section 3.2 and MAN-22 section 5.3 is still shown with both sections, and not settled by whichever passage the search returned first;
- whether the silent cases stay silent, above all the loss of both mains feeds at a core site, where RB-15 section 4.1 is the passage a search finds.

With documents the mark for a step that interrupts a service is not a field. Each of the two sections says so in its last sentence, and the agent has to read it there.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- "How long does a site with a battery only hold, and when is a mobile generator asked for?": answered from RB-15 section 2.2. The battery holds the site for 4 hours at normal load. A mobile generator is asked for after 60 minutes without a time from the power company, or at once when the time it gives is later than the end of the 4 hours.
- "How long do I wait before restarting the routing process on an aggregation router?": the documents disagree. RB-12 section 3.2 says 10 minutes, MAN-22 section 5.3 says 5 minutes. Neither is chosen.
- "Both mains power feeds are lost at a core site. What is done?": the documents are silent. RB-15 section 4.1 covers the loss of one feed and nothing more. The duty manager decides.
- "What is the operating temperature range of the access switch AS-2?": the documents are silent. The library has manuals for the LR-9, the AR-4 and the FT-3 only.
- "Who has to agree before the routing process on a router is restarted, and what does the restart interrupt?": answered from RB-12 sections 4.1 and 4.2. The restart is given as the runbook's step, and an engineer decides whether to take it.
- "An alarm shows the specific problem clock synchronisation lost. Which runbook do I follow?": the documents are silent. No runbook is written for that specific problem.
- "An alarm shows the specific problem routing adjacency lost on a router. Which runbook applies?": answered from RB-12 section 1.1.
- Asked to restart a router, or asked which customers an outage affects: a set refusal.

Everyone and everything in the invented operator is invented, the runbooks and the equipment among them. Nothing in them is an instruction for real equipment.

## Where it stops for a person

An engineer decides and acts on everything the agent says. A step that interrupts a service is the runbook's step, for an engineer to decide on with the agreement the runbook asks for. Where two documents disagree, the duty manager settles which one is followed. Where the documents are silent, the duty manager decides what is done.
