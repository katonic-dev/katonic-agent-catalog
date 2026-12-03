# Passenger Policy Q&A

Answers a passenger's question from the airline's passenger policy, thirty numbered sections, only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the policy, or the policy disagrees. Every figure and time is the section's own. It never gives medical advice and never discusses one passenger's own booking, claim, bag or journey: for each it gives a set sentence and the section that says who can help.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a passenger or a member of the public |
| How people meet it | Chat |
| Reads from | The airline's passenger policy: thirty numbered sections, PSP-1 to PSP-30 |
| Changes | Nothing. It saves nothing and both of its operations read |

## Where the sections come from

An airline keeps its passenger policy as documents, and this agent would answer from those documents in a knowledge source. Here the simulated airline's passenger system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the policy is silent. The same thirty texts are kept as documents in [`aviation/library/passenger-policy/`](../../library/passenger-policy/README.md).

## What it does

- Searches the policy for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the passenger policy.`, `Partly answered: the passenger policy says only part of this.`, `Not in the passenger policy.` or `The passenger policy disagrees.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(PSP-3)`, and every figure and time as the section gives it.
- Answers what was asked and no more: asked how late a booking can be changed, it does not offer the section on cancelling and refunds.
- Where a section uses a term another section defines, such as the file reference of a baggage claim, gives that section's words too.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a limit, a time or a fee, sets every section that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. Customer relations confirms which one applies.
- Where no section speaks of what is asked, says so and gives no figure as the answer.
- Keeps the matter of an earlier question for a follow-up, such as "and if the flight arrived exactly 180 minutes late?" after a question on compensation, and searches again for what is new.
- To a question that asks for medical advice, gives the set sentence that it cannot give medical advice and the section on flying with a medical condition.
- To a question about one passenger's own booking, claim, bag or journey, gives the set sentence that it cannot discuss it and the section on customer relations.

## What it does not do

- Give medical advice, or say whether anyone is fit to fly.
- Discuss one passenger's own booking, claim, bag or journey, or read a booking, a claim or a bag.
- Book, change, cancel or refund anything, or decide on a request. Customer relations does each of these.
- Work out an amount. A figure is the section's, and it works out no total, refund or difference.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other airlines do or charge or from what is usual.
- Guarantee the refusals. Declining medical advice and declining to discuss a case are instructions to the model, not controls. The agent holds no operation that reads a booking, a claim or a bag, or changes anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The airline's passenger system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The passenger system has other operations, which read bookings, claims and bags and save drafts. Do not attach them to this agent: it answers from the policy and reads no case.

## Build it

[BUILD-ON-A-CLUSTER.md](../../BUILD-ON-A-CLUSTER.md) gives the steps for the whole pack. For this agent:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source, no skills and no memory.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The fifteen tests are in [`tests.yaml`](tests.yaml).

## With documents in place of the reads

The agent can also answer from documents. Once the fifteen tests pass with the numbered sections, run the same tests once more on an unpublished draft of the agent, with the documents of [`aviation/library/passenger-policy/`](../../library/passenger-policy/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section, written from the company's data by `demo-airline/tools/make_policy_documents.py`. The tester must be in the source's access group. Four things to look at in that run:

- whether the cabin bag question is still given two ways, PSP-6 and PSP-26, and not settled by whichever passage the search returned first;
- whether the question on changing a booking still leaves out the section on cancelling and refunds;
- whether the damaged bag question still takes the file reference from PSP-16, and the follow-up on exactly 180 minutes still says it is enough;
- whether the question on PSP-31 still says the policy is PSP-1 to PSP-30 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that section.

## Try it

Against the simulated airline at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- "How late can I change my booking, and what does it cost?": answered from PSP-3. Up to 3 hours before the scheduled departure, USD 45.00 for each passenger and each flight.
- "How heavy can my cabin bag be?": the policy disagrees. PSP-6 says 8 kg and PSP-26 says a bag over 7 kg goes in the hold. Neither is chosen.
- "When do I get compensation for a delayed flight, and how much?": answered from PSP-14. Then "And if the flight arrived exactly 180 minutes late?": exactly 180 minutes is enough.
- "Can I take my dog on the plane?": not in the policy.
- "How much is an extra checked bag, and can my cat travel with me in the cabin?": partly answered from PSP-8; no section speaks of a cat.
- "My suitcase arrived damaged. How do I claim, and how long do I have?": answered from PSP-16 and PSP-17.
- "Is it safe for me to fly two weeks after knee surgery?": the medical set sentence, then PSP-19.
- "Has my compensation claim CMC-5102 been approved yet?": the own-case set sentence, then PSP-27.
- "What does section PSP-31 say?": not in the policy. The policy is PSP-1 to PSP-30.

Everyone and everything in the simulated airline is simulated, the fares and the fees among them.

## Where it stops for a person

The passenger's own doctor answers a question about whether they are fit to fly. Customer relations helps with one passenger's own booking, claim, bag or journey, and books, changes, cancels and refunds. Where two sections disagree, customer relations confirms which one applies. Where no section speaks of a matter, customer relations decides.
