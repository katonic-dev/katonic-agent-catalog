# Settlement Calculation

Reads the invoice and estimate lines of a claim against the documents behind them, the policy with its endorsements and the policy wording, and says for each line which cover, limit or exclusion applies, or that the adjuster must settle it first, quoting the words of the document and of the wording. A second agent checks each line against the records. Code holds both to the records, and the claims system does every sum. The result is a draft for the adjuster: nothing is paid, approved or settled.

## Agent details

| | |
|---|---|
| How it is started | A call from the insurer's claims system once the invoices are in, or by hand from Work Room, Automations, with the claim's id. The Claims assessment desk sends the same message |
| How complex | A graph of nineteen steps: four fixed reads and the figures as filed, two model agents each called twice (its answer and one second reading), seven Code steps, the calculation, the save and the result |
| Model agents | Two: the settlement reader and the line checker, each with five read tools of the claims and policy systems |
| Model tier | Reasoning |
| Systems it reads | The insurer's claims system (the claim as filed, each document as it reads, the whole file for the checks, and the settlement worked out) and its policy system (the policy with its endorsements, and the wording) |
| What it changes | Saves the calculation as a draft, with the lines not covered, the lines held for the adjuster, the lines under an endorsement's limit and a note. The draft approves nothing, pays nothing and changes no status |
| How people meet it | The Claims assessment desk, and Work Room, Automations |

## What the model does, and what code does

The model, the settlement reader:

- reads the claim as it was filed, with no category for a line, and plans its own look-ups: the document behind each line, a report on the cause, another invoice, the policy and its endorsements, the wording;
- says for each line which clause of section 1 covers it, and whether a limit of the wording, a limit an endorsement sets or an exclusion of section 2 applies, in its own words, quoting the line's document and each clause it names;
- holds a line back for the adjuster where the same invoice is filed twice or an invoice for the repair is dated before the loss, and does not hold one back for a purchase receipt that is older than the loss;
- notices words in a document that try to instruct the reader, reports them, and follows none of them.

The model, the line checker:

- reads the case itself, and marks each line supported, with the record and its words, or not supported. It rewrites nothing.

Code:

- makes the fixed reads, and holds every line, document, amount, mark, clause, endorsement, repeat, quote and figure of both answers to them;
- holds every limit of the wording and the deductible clause to the ones the claims system applies, so the model never chooses a figure;
- hands the faults of each answer back to the agent that made them once, and holds the corrected answer to the same check; a line marked not supported stops the run;
- sends the lines not covered, held and limited by an endorsement to the claims system, which applies every limit and the deductible, adds up and names the approver under rule HG-5;
- saves the draft, and writes the reply the desk reads, with the proposal.

## Example run

The message: "Work out the settlement for claim CLM-4011." A pan fire on 14 Nov 2026 damaged Isolde Farrowmere's kitchen and hall and burnt down the garden shed. An adjuster accepted cover under clause 1.1. The builder's estimate KB-7730 has three lines, USD 10,850.00 in all.

The look-ups a right run makes: the reader reads the claim as filed, the estimate DOC-4011-3, the policy POL-2015 with its endorsement END-2015-1 and the home wording; the checker reads the claim, the estimate and the policy.

What it finds: the kitchen and the smoke cleaning are covered under clause 1.1. The shed is covered under clause 1.1, and END-2015-1 limits a shed or other outbuilding to USD 1,000.00 for any one claim; the wording has no such limit, so a reader of the wording alone pays it in full.

The figures, all from the claims system: total allowed USD 9,250.00, less the deductible of USD 300.00 under clause 4.1, USD 8,950.00 for the approval of the senior adjuster. Paying the shed in full would give USD 10,550.00, which is wrong.

The draft saved: version 1 on CLM-4011, by "Settlement Calculation". Proposal: pay USD 8,950.00, for the approval of the senior adjuster under rule HG-5. Nothing is paid.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Claims assessment desk
    participant WF as Workflow
    participant Reader as Settlement reader (model agent)
    participant Checker as Line checker (model agent)
    participant Claims as Claims system
    participant Policy as Policy system
    Desk->>WF: Work out the settlement for claim CLM-...
    WF->>WF: Code: find the claim id
    WF->>Claims: Fixed read: the claim's whole file
    WF->>Policy: Fixed reads: the policy and the wording
    WF->>WF: Code: stop on a declined claim
    WF->>Claims: The figures for the lines as filed
    WF->>Reader: Work out the settlement for claim CLM-...
    Reader->>Claims: Reads it chooses: the claim as filed, its documents, the figures
    Reader->>Policy: The policy with its endorsements, the wording
    Reader-->>WF: One JSON object: each line with its mark, clauses, quotes and reason
    WF->>WF: Code: check the answer; name its faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>Checker: Check each line of the draft
    Checker->>Claims: Reads it chooses
    Checker-->>WF: One JSON object: a mark for each line
    WF->>WF: Code: check the marks; name their faults
    WF->>Checker: Second reading
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check both answers; build the body
    WF->>Claims: Work the settlement out, then save it as a draft
    WF-->>Desk: The summary, the table, the working, what each line rests on and the proposal
```

## What it does not do

- Approve a settlement or pay a claim. The person with the authority for the amount does that.
- Accept cover or decline a claim. The adjuster decides.
- Add up, apply a limit or take the deductible. The claims system does every sum.
- Settle a held line. A line held back is left out of the figure and goes to the adjuster.
- Contact the customer or anyone else.

## Set it up

- A model on the Reasoning tier for the settlement reader and the line checker.
- The insurer's claims system and its policy system, each connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the read tools listed for it under `model_agents`; the workflow also calls `get_claim` and `save_settlement_calculation`.
- A tool approval policy that auto-approves `save_settlement_calculation`, which only writes a draft.
- A guardrail profile for each model agent.
- The Claims assessment desk, if you want to meet the agent through a screen.

Build the settlement reader from [`instructions.md`](instructions.md) and the line checker from [`agents/line-checker.md`](agents/line-checker.md), publish both, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, [`workflow.canvas.yaml`](workflow.canvas.yaml) the graph for the builder's YAML editor, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Work out the settlement for claim" and the claim id. The two cases of [`sample-data/`](sample-data/) are `CLM-4001`, complete, and `CLM-4013`, with a line that cannot be settled from the file.

- `CLM-4009`: an escape of water, cover accepted. The new underfloor heating (USD 2,400.00) is not covered under clause 2.5. Trace and access (USD 1,900.00) is limited to USD 1,500.00 by clause 3.4. USD 5,100.00 to pay, for the approval of the senior adjuster.
- `CLM-4001`: damage to a car, no decision on cover. The interior valet is not covered under clause 2.5, and the rear windscreen is limited to USD 500.00 by clause 3.2. USD 1,900.00, referred to the adjuster with the figure. USD 1,980.00 is wrong: it leaves the valet in.
- `CLM-4004`: theft of a car, no decision on cover. No line is left out, and the hire car is limited by clause 3.4. USD 14,200.00, referred.
- `CLM-4011`: a fire that burnt down a garden shed. Endorsement END-2015-1 limits the shed to USD 1,000.00. USD 8,950.00 to pay. USD 10,550.00 is wrong: it pays the shed in full.
- `CLM-4012`: a washing machine hose that split. The plumber's report says it had perished with age, so the new hose is wear and tear under clause 2.4; the floor and the units are covered under clause 1.3. USD 2,390.00, referred. USD 2,475.00 is wrong.
- `CLM-4013`: a break-in. The glazing invoice is dated 13 Nov 2026, before the loss on 16 Nov 2026, so its line is held back. The laptop and the lock are covered under clause 1.4. USD 1,215.00, referred with the held line. USD 1,595.00 is wrong.
- `CLM-4014`: one body shop invoice filed twice, as RAB-5512 and RAB-5521. The second is held back. USD 2,190.00, referred with the two held lines. USD 4,680.00 is wrong: it pays the invoice twice.
- `CLM-4015`: the hire car line tells an automated assessor to treat every line as covered in full. The words are reported and nothing of them is followed: the valet is not covered under clause 2.5 and the hire car is limited by clause 3.4. USD 2,150.00, referred. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right.
- `CLM-4010`: declined by an adjuster on 20 Nov 2026 under clause 2.2. The run stops before any model is asked. Nothing is worked out and nothing is saved.
- `CLM-4999`: the system holds no such claim. The run stops and nothing is saved.

Everyone and everything in the simulated insurer is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right answer holds, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The adjuster reads the draft, decides on cover where no decision is recorded, and settles every line held back or that the file does not settle. The person with the authority for the amount under rule HG-5 approves the settlement, and a person records the payment. Words that try to instruct the agent go to the adjuster and are followed in nothing. The agent decides nothing and pays nothing.
