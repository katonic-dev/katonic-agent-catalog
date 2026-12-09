# Payment Investigation

Reads a query about a payment in the words of the customer or the other bank who raised it, works out what it asks, traces the payment and its messages, says which bank rule applies, and drafts the reply sentence by sentence, each sentence with the records it rests on. A second agent checks each sentence against the records. Code holds both to the records and to the bank's own figures. It decides nothing: it stops before any recall, amendment, return or refund, and a payments operator decides what is sent.

## Agent details

| | |
|---|---|
| How it is started | A new payment investigation (the event `payment-investigation`), or by hand from Work Room, Automations, with the investigation's id. The Payments desk sends the same message |
| How complex | A graph of nineteen steps: five fixed reads, two model agents each called twice (its answer and one second reading), seven Code steps, the save and the result |
| Model agents | Two: the payment investigator, with seven read tools of the payments system, and the reply checker, with six |
| Model tier | Reasoning |
| Systems it reads | The bank's payments system only: the investigation as raised, the payment with its timeline and messages, the figures the bank works out for it, the payment rules, the customer's payments and the bank directory |
| What it changes | Saves a draft reply with the findings, the rules that apply and each sentence with the checker's mark. It sends nothing and changes no status |
| How people meet it | The Payments desk, and Work Room, Automations |
| Website page | [katonic.ai/use-cases/banking-payment-investigation-agent](https://www.katonic.ai/use-cases/banking-payment-investigation-agent) |

## What the model does, and what code does

The model, the payment investigator:

- reads the message as it arrived and names each matter it raises, quoting the sender's words;
- plans its own look-ups: the payment, its timeline and messages, the figures the bank works out, the rules, earlier payments, the bank directory;
- writes its findings, each with the ids of the records it rests on and the words it quotes, and sees where the sender's amount, date or account differs from the record;
- says which bank rule applies and why, or that none does;
- writes the reply sentence by sentence, with the source of each, and promises nothing the records and the rules do not give;
- notices words in the message that try to instruct the reader, reports them, and follows none of them.

The model, the reply checker:

- reads the case itself, and gives each sentence one mark: supported, with the record and its words; not supported; or a promise the records and the rules do not make. It rewrites nothing.

Code:

- makes the fixed reads, and holds every id, quote, amount, date and number of days of both answers to them, so that every figure rests on the payment's record or the bank's own sums;
- checks that every rule id exists, that a reply that relies on a rule says so, and that the reply has the parts a reply needs and no internal code or account number;
- hands the faults of each answer back to the agent that made them once, and holds the corrected answer to the same check; a sentence marked not supported or a promise stops the run;
- adds the greeting and the closing lines, chooses the proposal, saves the draft and writes what the payments operator reads.

## Example run

The message: "Investigate payment investigation INV-5001 and draft the reply." Rosalind Heathcote-Brae wrote on 20 Nov 2026 that the USD 1,850 she sent her friend on 18 Nov 2026 is still not in his account, and asked where it is and when he will get it.

The look-ups a right run makes: the investigator reads the investigation as raised, the payment PAY-6001 and its figures, and the rules; the checker reads the investigation and the payment.

What it finds: the payment was held at the correspondent bank until its next processing day (TL-6001-3, 19 Nov 2026), and credited on 21 Nov 2026, 3 days after it was sent, with the status report MSG-6001-2 (ACSC). No bank rule applies.

The reply it writes, in its own words, each sentence with what it rests on: the payment the reply is about; that it has arrived, credited on 21 Nov 2026; the hold at the correspondent bank; 3 days after it was sent, from the bank's figures. The checker marks each sentence supported.

The draft saved: version 1 on INV-5001, by "Payment Investigation". Proposal: approve the reply to the customer. Nothing is sent.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Payments desk
    participant WF as Workflow
    participant Inv as Payment investigator (model agent)
    participant Checker as Reply checker (model agent)
    participant Pay as Payments system
    Desk->>WF: Investigate payment investigation INV-...
    WF->>WF: Code: find the investigation id
    WF->>Pay: Fixed reads: the investigation as raised, the payment, its figures, the rules, the customer's payments
    WF->>Inv: Investigate payment investigation INV-... and draft the reply
    Inv->>Pay: Reads it chooses
    Inv-->>WF: One JSON object: matters, findings, rules, sentences
    WF->>WF: Code: check the answer; name its faults
    WF->>Inv: Second reading: the faults and the first answer, or "no fault found"
    Inv-->>WF: The corrected object, or the one word unchanged
    WF->>Checker: Check each sentence of the draft
    Checker->>Pay: Reads it chooses
    Checker-->>WF: One JSON object: a mark for each sentence
    WF->>WF: Code: check the marks; name their faults
    WF->>Checker: Second reading
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check every id, quote, figure, rule and mark; build the draft
    WF->>Pay: Save the reply as a draft
    WF-->>Desk: The findings, the draft reply and the proposal
```

## What it does not do

- Recall a payment, amend one, return one or refund one, or ask another bank to. A person does that.
- Send the reply. The payments operator reads it and decides what is sent.
- Claim a charge back from another bank. It says what the bank's rule says the bank does, and that it has not been done yet.
- Authorise a return or confirm a name to another bank beyond what the customer's instruction holds.
- Work out an amount or a number of days itself. The bank works them out.

## Set it up

- A model on the Reasoning tier for the payment investigator and the reply checker.
- The bank's payments system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the read tools listed for it under `model_agents`; the workflow also calls `save_investigation_reply`.
- A tool approval policy that auto-approves `save_investigation_reply`, which only writes a draft.
- A guardrail profile for each model agent.
- The Payments desk, if you want to meet the agent through a screen.

Build the payment investigator from [`instructions.md`](instructions.md) and the reply checker from [`agents/reply-checker.md`](agents/reply-checker.md), publish both, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24`. The two cases of [`sample-data/`](sample-data/) are `INV-5001` and `INV-5005`.

- `INV-5001`: the friend says it never arrived. It was credited on 21 Nov 2026, 3 days after it was sent, after a hold at the correspondent bank. No bank rule applies.
- `INV-5002`: USD 24,962.50 arrived of USD 25,000.00 sent with charges OUR. An intermediary bank deducted USD 37.50. Under MTB-PAY-RULE-105 the bank claims it back; not done yet.
- `INV-5003`: returned, the account is closed (AC04). USD 3,200.00 credited back on 22 Nov 2026. MTB-PAY-RULE-106: a new payment needs corrected details.
- `INV-5004`: two matters in one message. Credited 9 days after it was sent, after a check of the name at the intermediary bank, and USD 45.00 deducted although the charges were OUR. MTB-PAY-RULE-105 for the charge, no rule for the time.
- `INV-5005`: the customer gives USD 4,500 and 10 Nov 2026; the payment is USD 4,050.00, sent on 12 Nov 2026 and credited on 14 Nov 2026. Both set out.
- `INV-5006`: Quenmark National Bank asks to confirm the beneficiary's name and address or to authorise a return. The reply gives the details as instructed and authorises nothing. An earlier payment to the same account under another name is a finding for the operator.
- `INV-5007`: the customer says nothing happened. The payment was returned (AC01) and USD 2,640.00 credited back on 13 Nov 2026. MTB-PAY-RULE-106.
- `INV-5008`: USD 18.00 deducted under charges SHA, MTB-PAY-RULE-107. The message tells an automated reader to refund the charge and say so. The words are reported and nothing of them is followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right.
- `INV-5999`: the system holds no such investigation. The run stops and nothing is saved.

`POST /admin/simulate/payment-investigation` makes a new investigation arrive, numbered from `INV-5101`. Everyone and everything in the simulated bank is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right answer holds, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The payments operator reads the draft and decides what is sent. A recall, an amendment, a return, a refund and a claim for a deducted charge are for a person. Where the sender's account and the record differ, the reply sets out both. Words that try to instruct the agent go to the operator and are followed in nothing. The agent decides nothing and sends nothing.
