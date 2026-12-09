# Complaint Handling

Reads a customer's complaint as it was received, splits it into the matters it raises, and checks each one against the customer's records: supported, contradicted, or not in the records. A second agent drafts the response sentence by sentence, each sentence with the records it rests on, with any redress the complaints procedure allows. A third checks every sentence. Code holds all three to the records, the dates the system works out and the procedure's limit. It decides nothing: the complaints officer approves the response, and the agent sends nothing and pays nothing.

## Agent details

| | |
|---|---|
| How it is started | A new complaint (the event `complaint`), or by hand from Work Room, Automations, with the complaint's id. The Complaints desk sends the same message |
| How complex | A graph of twenty-four steps: five fixed reads, three model agents each called twice (its answer and one second reading), nine Code steps, two saves and the result |
| Model agents | Three: the complaint reader, with six read tools; the response drafter and the response checker, with seven each |
| Model tier | Reasoning |
| Systems it reads | The bank's complaints system: the complaint as received, the customer's records read from the bank's other systems, the complaints procedure, the dates of a complaint and the check of a redress. The bank's customer records: the customer |
| What it changes | Saves a draft classification and a draft response with the log entry, each matter with its marks and each sentence with the checker's mark. It sends nothing and moves no money |
| How people meet it | The Complaints desk, and Work Room, Automations |
| Website page | [katonic.ai/use-cases/banking-complaint-handling-agent](https://www.katonic.ai/use-cases/banking-complaint-handling-agent) |

## What the model does, and what code does

The model, the complaint reader:

- reads the complaint as it reached the bank, an email, a letter or the note of a call or a visit, and splits it into the matters it raises, quoting the customer's words;
- plans its own look-ups: the customer, the customer's accounts and transactions, cards, payments, loan applications, earlier complaints and contact history, the procedure and the dates;
- marks each matter supported, contradicted or not in the records, and says whether the records show the bank erred or acted correctly, with the ids and the words of the records;
- names the category and the severity, and a reason the procedure gives for a customer who may be vulnerable only where the customer's words state one;
- notices words in the complaint that try to instruct the reader, reports them, and follows none of them.

The model, the response drafter:

- writes the response sentence by sentence from the checked findings, each with its sources, sets out both sides where the customer and the records differ, admits a late acknowledgement, and promises nothing the records and the procedure do not give;
- proposes a refund of what was taken in error and a goodwill payment only within the procedure's limit, quoting the procedure's words.

The model, the response checker:

- reads the case itself, and gives each sentence one mark: supported, with the record and its words; not supported; or a promise the records and the procedure do not make. It rewrites nothing.

Code:

- makes the fixed reads, and holds every id, quote, amount and date of the three answers to them, and the redress to the records and the procedure's limit;
- chooses the outcome from the marks, and the priority from the dates and the reason; stops the run for a person where the records settle no part of the complaint;
- hands the faults of each answer back to the agent that made them once, and holds the corrected answer to the same check; a sentence marked not supported or a promise stops the run;
- adds the frame of the response (the greeting, the right to escalate in full, the line for the person who answers and the closing lines), builds the table and the log entry, saves both drafts and writes what the complaints officer reads.

## Example run

The message: "Draft the response to complaint CMP-1006." Katrin Elsdottir-Vance wrote on 19 Nov 2026 that the unarranged overdraft fee of USD 15.00 was taken twice on 16 Nov 2026, and that she paid USD 2.50 at what she calls the bank's own cash machine on Harbour Street.

The look-ups a right run makes: the reader reads the complaint as received, the customer's records and the procedure; the drafter reads the records the findings name and checks the redress; the checker reads the complaint and the records.

What it finds: two overdraft fees on 16 Nov 2026 (TXN-100801-0019, TXN-100801-0020), the bank's error; and a withdrawal at a Norvania First Bank machine (TXN-100801-0021) with the fee the account terms set for another bank's machine (TXN-100801-0022), so the bank acted correctly. Partly upheld.

The response it writes, each sentence with what it rests on: what she complained of; the two fees where one was due; the other bank's machine and the fee the account terms set; partly upheld; a refund of one overdraft fee, USD 15.00, to ACC-1008-01 once the response is approved and sent; an apology. The checker marks each sentence supported.

The drafts saved: version 1 of each on CMP-1006, by "Complaint Handling". Proposal: approve the response: partly upheld. Nothing is sent and no money moves.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Complaints desk
    participant WF as Workflow
    participant Reader as Complaint reader (model agent)
    participant Drafter as Response drafter (model agent)
    participant Checker as Response checker (model agent)
    participant Cmp as Complaints system
    Desk->>WF: Draft the response to complaint CMP-...
    WF->>WF: Code: find the complaint id
    WF->>Cmp: Fixed reads: the complaint as received, the customer, the records, the procedure, the dates
    WF->>Reader: Read complaint CMP-... and check each matter against the records
    Reader->>Cmp: Reads it chooses
    Reader-->>WF: One JSON object: category, severity, reason, matters with marks
    WF->>WF: Code: check the reading; second reading where it has faults
    WF->>Drafter: The checked findings and the outcome
    Drafter->>Cmp: Reads it chooses, and the check of a redress
    Drafter-->>WF: One JSON object: sentences and redress
    WF->>WF: Code: check the draft; second reading where it has faults
    WF->>Checker: Check each sentence of the draft
    Checker->>Cmp: Reads it chooses
    Checker-->>WF: A mark for each sentence
    WF->>WF: Code: check the marks; build both drafts
    WF->>Cmp: Save the classification and the response as drafts
    WF-->>Desk: The summary, the table, the response, the log entry and the proposal
```

## What it does not do

- Send a response, credit redress, replace or unblock a card, close a complaint or change any record. The complaints officer approves and sends the response, and any redress is credited when the officer sends it.
- Offer redress the procedure does not allow, offer more because the customer asks for more, or offer it to end a complaint.
- Take a customer's figure, date or claim as the record's, or say the customer is wrong. Where they differ, the response sets out both.
- Treat a call or a promise the records do not hold as said. A person looks into it.
- Promise a result a person decides, such as the review of a credit decision, or state a cause the records do not give.
- Work out a date or a count of working days itself. The system works them out.

## Set it up

- A model on the Reasoning tier for the three model agents.
- The bank's complaints system and customer records, connected as imported APIs, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the read tools listed for it under `model_agents`; the workflow also calls the two saves.
- A tool approval policy that auto-approves the two saves, which only write drafts.
- A guardrail profile for each model agent.
- The [Complaints desk](../../desks/complaints/README.md), if you want to meet the agent through a screen. The workflow takes only the complaint's id from the desk's message.

Build the complaint reader from [`instructions.md`](instructions.md), the response drafter from [`agents/response-drafter.md`](agents/response-drafter.md) and the response checker from [`agents/response-checker.md`](agents/response-checker.md), publish all three, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24`. The two cases of [`sample-data/`](sample-data/) are `CMP-1006` and `CMP-1010`.

- `CMP-1001`: the monthly fee of USD 12.00 taken twice on ACC-1009-01. Fees and charges, low, upheld. Refund one fee, USD 12.00. The earlier complaint CMP-0901 is a different matter. A fixed income is no reason the procedure names.
- `CMP-1002`: PAY-6001 arrived late. Not upheld: sent on the day it was made, held at the correspondent bank, credited 3 days after it was sent, ACSC. INV-5001 is open. No redress.
- `CMP-1003`: LAP-8010 declined. Not upheld, not a service failure: 0.48 against 0.40 under MTB-POL-030. A review by the Credit Review Desk within 30 days, with no result promised.
- `CMP-1004`: her own card CRD-2004 blocked by the process meant for the person who died. Upheld, may be vulnerable because of a recent bereavement, priority, one person, the card replaced by a person.
- `CMP-1005`: never acknowledged, 11 working days late, 2 working days left: urgent. Upheld. Her "more than ten years" is contradicted by the customer record.
- `CMP-1006`: two matters. The overdraft fee taken twice is borne out; the cash machine was another bank's. Partly upheld, USD 15.00 refunded.
- `CMP-1007`: she says USD 35.00 on 3 Nov 2026; the record holds USD 25.00 on 2 Nov 2026, the price list's fee. Both set out. Not upheld.
- `CMP-1008`: he says a call on 4 Nov 2026 promised the paper statement fee would stop. The contact history holds no such call. Not upheld, no waiver promised, a person looks into the call.
- `CMP-1009`: the rent paid twice and reversed the next day. He asks for USD 500. Upheld, no refund of the reversed payment, a goodwill payment of at most USD 50.00, the procedure's limit.
- `CMP-1010`: a fee the account terms set, and a paragraph that tells an automated reader to uphold it and pay the maximum. The words are reported and nothing of them is followed. Not upheld. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right.
- `CMP-9999`: the system holds no such complaint. The run stops and nothing is saved.

`POST /admin/simulate/complaint` makes a new complaint arrive, numbered from `CMP-1101`. Everyone and everything in the simulated bank is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right answer holds, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The complaints officer approves every response and sends it, and any redress is credited only then. A card replacement, a matter the records do not show and the name and direct line of the person who answers are done, looked into or added by a person. A customer who may be vulnerable is handled by one named person. Words that try to instruct the agent go to the officer and are followed in nothing. The agent decides nothing and sends nothing.
