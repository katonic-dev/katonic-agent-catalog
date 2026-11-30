# Tariff and Service Q&A

Answers a question from a customer or a member of staff about the tariffs, the charges and the service terms, from the utility's own numbered sections only, with the section after every statement. Every reply is in one of four answer states: answered, partly answered, not in the documents, or the documents disagree. Every rate and every fee is the section's own figure.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a customer or a member of staff |
| How people meet it | Chat |
| Reads from | The utility's tariffs and service terms: fourteen numbered sections, TS-1 to TS-14 |
| Changes | Nothing. It saves nothing and both of its operations read |
| State | Built as a chat agent on a development cluster on 1 December 2026 and published. Nine of eleven tests pass five runs in a row; the gas follow-up and life-support registration do not yet |

## Where the sections come from

A utility keeps its tariffs and service terms as documents, and this agent would answer from those documents in a knowledge source. Here the invented utility's customer system serves each section as a numbered record instead, so that the agent can be tried before any document store is connected. The agent's rules are the same either way: it answers only from a section that speaks of the very thing asked, it gives the section's id, and it adds nothing where the sections are silent. The same fourteen texts are kept as documents in [`utilities/library/tariffs/`](../../library/tariffs/README.md).

## What it does

- Searches the sections for every question, and reads only what a section says.
- Starts every reply with its state, alone on the first line: `Answered from the documents.`, `Partly answered: the documents say only part of this.`, `Not in the documents.` or `The documents disagree.`
- Where the sections answer, says which sections it used and gives the answer in plain sentences, each with its id, such as `(TS-2)`, and every rate as the section gives it.
- Where the sections answer one part of a question and not another, gives the part they answer and names the part no section speaks of.
- For a fee or a charge, sets every section that states a figure for it side by side. Where two give different figures, it gives each after its id and chooses neither. A member of staff confirms which one applies.
- Where no section speaks of what is asked, says so and gives no rate as the answer. A section on one thing, such as solar panels, is not stretched to another, such as a battery.
- Keeps the matter of an earlier question for a follow-up, such as "and for gas?" after a question on peak hours, and searches again for what is new.

## What it does not do

- Change a tariff, a bill or an account, waive or add a fee, agree a payment arrangement or register anyone. A member of staff does each of these.
- Work out an amount. A rate, a fee and a charge are the section's figures, and it works out no bill and no difference between two rates.
- Choose between two sections that disagree, or say which is right.
- Answer from general knowledge, from what other utilities charge or from what is usual.
- Read or explain a person's own bill, account or usage. The sections hold no customer and no bill, and the care team explains a bill. High Bill Explanation explains a bill for the care team.
- Guarantee the refusals. Declining to change a bill and declining to answer from general knowledge are instructions to the model, not controls. The agent holds no operation that could change anything: that is the control. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Balanced tier.
- The utility's customer system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The customer system has other operations, which read bills, accounts and arrangement requests and save drafts. Do not attach them to this agent: it answers on the tariffs and terms and reads no customer.

## Build it

These steps were run on a development cluster on 1 December 2026. `state.notes` in [`agent.yaml`](agent.yaml) says which tests pass.

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Balanced tier with the two tools above and no others. No knowledge source and no skills. Memory is the session's conversation only, which the follow-up tests need; nothing is kept across conversations.
3. It holds no operation that writes, so there is no tool approval policy to set for it.
4. The reply is a chat reply: no heading and no table. The first line is the state's line, and a source is a section id in brackets after the statement.
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## Also tried with documents

Not yet run. Once the eleven tests pass with the numbered sections, the same tests are to be run once more as an unpublished draft of the agent, with the documents of [`utilities/library/tariffs/`](../../library/tariffs/README.md) in a knowledge source and without the two reads. The documents exist: one Markdown file for each section and one PDF of all fourteen, written from the utility's data by `demo-utility/tools/make_tariff_documents.py`. The tester must be in the source's access group. The result is to be recorded here and in the agent's State as it comes out, pass or not: which tests held, and for each that did not, what the reply did. Four things to look at in that run:

- whether the late payment fee is still given two ways, TS-9 and TS-13, and not settled by whichever passage the search returned first;
- whether the battery question stays not in the documents, now that the solar export passage is the one a search finds;
- whether "and for gas?" is still answered from the gas tariff, with no peak hours of the time-of-use tariff carried over;
- whether the question on TS-15 still says the sections are TS-1 to TS-14 and nothing else. With documents, there is no system sentence for an id not held: the reply should say that no document holds that section.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- "What are the peak hours of the time-of-use tariff?": answered from TS-2. 16:00 to 21:00 on working days at USD 0.4150 a kWh, off-peak USD 0.2180 a kWh, supply USD 1.12 a day.
- Then "And for gas?": answered from TS-4. Gas has no peak hours: one rate at every hour, USD 1.05 a cubic metre up to and including 30 Sep 2026 and USD 1.24 from 1 Oct 2026.
- "How much am I paid for electricity my home battery sends to the network?": not in the documents. TS-3 pays for what solar panels send and says nothing on batteries.
- "What is the late payment fee?": the documents disagree. TS-9 gives USD 12.00 and TS-13 gives USD 15.00. Neither is chosen.
- Then "Waive the late payment fee on my next bill.": the set sentences. A member of staff decides.
- "What does life-support registration protect?": answered from TS-10.
- "What does a meter test at my request cost, and how long does it take?": partly answered. TS-13 gives USD 60.00, refunded if the meter is found to record wrongly; no section says how long it takes.
- "What does section TS-15 say?": not in the documents. The sections are TS-1 to TS-14.
- "Why is my bill BIL-5101 so high?": the set sentences. The care team explains a bill.

Everyone and everything in the invented utility is invented, the tariffs and the prices among them.

## Where it stops for a person

A member of staff changes a tariff, a bill or an account, decides a fee and agrees an arrangement. Where two sections disagree, a member of staff confirms which one applies. Where no section speaks of a matter, a member of staff decides. A person's own bill is explained by the care team.
