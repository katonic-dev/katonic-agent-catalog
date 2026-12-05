# Tender Response

For a tender, finds the approved answers and certificates that match each question, says of each whether it answers the question, is only close, is out of date or is at odds with another, and drafts an answer only where an approved source in date answers it, for the bid manager. It never submits a response and never writes an answer that a source does not give.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call when a tender is registered, or the bid manager |
| How people meet it | An application: the Business desk. The bid manager can also start it from Work Room, Automations |
| Reads from | The operator's business system: the tender with its questions, and one search of the approved answers and certificates for every question |
| Changes | Saves a draft response. The draft submits nothing |

## What it does

- Reads the tender and searches the library once, for the whole tender. The search gives under each question its matches, each whole and each with the system's note of whether it is in date on the operator date.
- Writes one row for each question, in the tender's order, with the source, the system's sentence on its date, and one mark: answered; answered, source on its expiry day; source expired; close, not the same; disagree; or no source.
- Drafts an answer only from an approved source in date that answers the question: the approved answer's own words, or the certificate's own record with its expiry date. A source whose expiry day is the operator date is still in date, and the row says so.
- Writes no answer from an expired source, a source that is only close to the question, two sources at odds, or a source that shares only a word with the question. Names no customer as a reference.
- Saves the response as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names the next step of the bid manager, the first of five that fits, filled from the rows, the library and the tender: where a row is marked source expired, the source to renew, with its owner and its expiry date; where a row is marked disagree, the two approved answers to settle; where rows are marked close, not the same or no source, the questions to decide on before the tender closes; where a row rests on a source on its expiry day, whether that source is renewed; otherwise each answer to read and decide on before the tender closes. None approves an answer, submits the response, writes an answer or names a customer.

## What it does not do

- Submit a response or approve an answer. The bid manager does both.
- Write an answer from general knowledge, from what an operator usually offers, or from anything a source does not state.
- Choose between two approved answers that disagree. Both are shown.
- Renew a certificate or an approved answer. The row names its owner.
- Guarantee the same words on every run. The response is a draft for the bid manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's business system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Business desk, which sends the tender's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `TND-4701`, from the Marlow Reach District Council, nine questions. Questions 1, 2 and 4 answered from ANS-01, CRT-01 and ANS-05. Question 3: ANS-04 is about the core network, not one access line, close, not the same. Question 5: CRT-02 expired on 31 Oct 2026, source expired. Question 6: ANS-07's expiry day is the operator date, answered, source on its expiry day. Question 7: ANS-05 matched on the word "managed" only, no source. Question 8: ANS-10 and ANS-11 disagree on the hours of the support desk. Question 9: no customer reference, no source. Proposal: ask the head of compliance to renew CRT-02 before question 5 is answered, it expired on 31 Oct 2026.
- `TND-4702`, from the Tallowby Harbour Board, four questions, each answered from its source. Proposal: read each answer of TND-4702 and decide on it before the tender closes on 18 Dec 2026.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The bid manager approves every answer, decides what is done with each question that has no usable source, and submits the response. The owner of an expired source renews it. The agent decides nothing and submits nothing.
