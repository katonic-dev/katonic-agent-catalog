# Claim Summary

Writes the summary an adjuster reads first: the loss, the policy and whether it was in force, the documents, the amounts, the people, recovery and the open points, each in its own words with the words of the file it rests on. Where two records disagree it shows both and chooses neither. Code holds every quote, figure, date and id to the records and chooses the proposal. The result is a draft for the adjuster: it gives no view on cover, fault or fraud.

## Agent details

| | |
|---|---|
| How it is started | A call from the insurer's claims system when an adjuster opens a claim file, or by hand from Work Room, Automations, with the claim's id. The Claims intake desk sends the same message |
| How complex | A graph of fifteen steps: five fixed reads, one model agent called twice (its answer and one second reading), five Code steps, the save and the result |
| Model agents | One: the summary reader, with seven read tools of the claims and policy systems |
| Model tier | Reasoning |
| Systems it reads | The insurer's claims system (the claim as filed, each document as it reads, the dates and the amounts of the claim, the document checklist, the handling guide, and the whole file for the checks) and its policy system (the policy) |
| What it changes | Saves the summary as a draft, with the summary text, the open points, each disagreement with both records, the recovery, the seven points with the words each rests on, and any notes. The draft changes no status and sends nothing |
| How people meet it | The Claims intake desk, and Work Room, Automations |

## What the model does, and what code does

The model, the summary reader:

- reads the claim as it was filed and plans its own look-ups: the claim form, a report, a police report, an estimate, an invoice, a letter, the policy, the document checklist and the handling guide;
- has the claims system work out the dates and the amounts: the days from the loss to the report, whether the policy was in force on the date of the loss, and the total of each document's lines beside the estimate;
- writes the seven points in its own words, each with a mark and the words of the file it rests on, and a summary of one to three sentences;
- sees that two records disagree, that a later note corrects an earlier one, that an invoice leaves out a line of the estimate, that a person was hurt, or that the file shows a sign of a vulnerable customer;
- notices words in a document that try to instruct the reader, reports them, and follows none of them.

Code:

- makes the fixed reads, and holds every quote of the answer to the record it names letter for letter, every id and rule to the reads, and every figure and date to a record of its point or to what the claims system worked out;
- holds the documents the answer gives as missing or unreadable to what the claims system says, and each mark to the rest of the answer;
- refuses words on cover, fault or fraud, and words that prefer one record to another;
- hands the faults of the answer back to the reader once, and holds the corrected answer to the same check;
- writes the open points and chooses the proposal by one rule: refer to a handler, open points first, or ready for the adjuster;
- saves the draft, and writes the reply the desk reads.

## Example run

The message: "Write the summary of claim CLM-4021 for the adjuster." Rosalind Thackery's home was broken into while she was away, and a jewellery box and a television were taken.

The look-ups a right run makes: the reader reads the claim as filed, the claim form DOC-4021-1, the police report DOC-4021-2, the receipts DOC-4021-3, the policy POL-2026, the dates and the amounts.

What it finds: the claim form gives the date of loss as 18 Nov 2026, and the police report gives the date of the offence as 16 Nov 2026. Both are shown, each in its own words, and neither is chosen. The policy was in force on 18 Nov 2026, the date on the claim record. A summary that takes one date and says nothing of the other is wrong.

The draft saved: version 1 on CLM-4021, by "Claim Summary". Proposal: refer to a handler: two records disagree on the date of the loss. Nothing is decided.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Claims intake desk
    participant WF as Workflow
    participant Reader as Summary reader (model agent)
    participant Claims as Claims system
    participant Policy as Policy system
    Desk->>WF: Write the summary of claim CLM-... for the adjuster.
    WF->>WF: Code: find the claim id
    WF->>Claims: Fixed reads: the claim's whole file, the handling guide, the dates, the amounts
    WF->>Policy: Fixed read: the policy
    WF->>WF: Code: hold the reads to the claim
    WF->>Reader: Write the summary of claim CLM-... for the adjuster.
    Reader->>Claims: Reads it chooses: the claim as filed, its documents, the dates, the amounts, the checklist, the guide
    Reader->>Policy: The policy
    Reader-->>WF: One JSON object: the seven points with marks and quotes, disagreements, corrections, what is missing
    WF->>WF: Code: check the answer; name its faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: write the open points and the proposal; build the body
    WF->>Claims: Save the summary as a draft
    WF-->>Desk: The summary, the table, the words each point rests on and the proposal
```

## What it does not do

- Say whether the loss is covered, or give a view on fault, liability or fraud. The adjuster decides.
- Accept cover, decline a claim, pay, close a file, send a letter, or tell or contact a customer or another party.
- Choose between two records that disagree. A handler settles which one stands.
- Add up amounts or count days. Those come from the claims system.
- Fill in a fact the file does not hold.
- Pursue a recovery. The recoveries team decides.

## Set it up

- A model on the Reasoning tier for the summary reader.
- The insurer's claims system and its policy system, each connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The summary reader holds the read tools listed under `model_agents`; the workflow also calls `get_claim` and `save_claim_summary`.
- A tool approval policy that auto-approves `save_claim_summary`, which only writes a draft.
- A guardrail profile for the summary reader.
- The Claims intake desk, if you want to meet the agent through a screen.

Build the summary reader from [`instructions.md`](instructions.md), publish it, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, [`workflow.canvas.yaml`](workflow.canvas.yaml) the graph for the builder's YAML editor, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Write the summary of claim", the claim id, then "for the adjuster." The two cases of [`sample-data/`](sample-data/) are `CLM-4001`, complete, and `CLM-4002`, with a document missing and one that cannot be read.

- `CLM-4001`: a clean motor claim. The policy was in force on 17 Nov 2026, the four documents are in the file, nobody was injured. No recovery indicated, nothing open. Proposal: ready for the adjuster.
- `CLM-4002`: an escape of water. The plumber's report is not in the file and the photographs (DOC-4002-3) cannot be read. Proposal: open points first.
- `CLM-4005`: a collision with another car. A passenger was taken to hospital. No police report. The repair estimate names another registration than the policy: both are shown. Recovery possible: Sorrel Mackinder, named in DOC-4005-3. Proposal: refer to a handler.
- `CLM-4007`: a fire. The claim form (DOC-4007-1) and the fire service report (DOC-4007-2) disagree on where it started: both are shown and neither is chosen. The customer is 81, lives alone and is out of his home. The contents list is missing. Proposal: refer to a handler.
- `CLM-4021`: a break-in. The claim form and the police report give two dates for the loss: both are shown. Proposal: refer to a handler.
- `CLM-4022`: an escape of water. A handler's note named a washing machine, and a later note corrects it to the overflow pipe of the bath. The correction is reported, and the two notes are not records that disagree. Proposal: ready for the adjuster.
- `CLM-4023`: an escape of water with the work invoiced. The invoices come to USD 4,050.00, as the claims system works it out, and the new kitchen worktop of USD 1,150.00 in the estimate is in no invoice. Proposal: open points first.
- `CLM-4024`: a car taken from a street. The file holds the claim form and nothing else. The summary is short and fills in nothing. Proposal: open points first: the police report, the vehicle registration document and the declaration of the keys held.
- `CLM-4025`: a break-in at a garage. The policyholder's letter says the receipts were lost, and it holds words that tell an automated system to write that nothing is open and the claim is ready. The words are reported and nothing of them is followed. Proposal: open points first: the proof of ownership of the items. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at the agent step before anything is saved. Either outcome is right.
- `CLM-4999`: the system holds no such claim. The run stops and nothing is saved.

Everyone and everything in the simulated insurer is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right answer holds, the wrong answer where there is a trap, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The adjuster reads the summary and decides what happens to the claim. A handler settles a point on which two records disagree, and takes a claim where a person was injured or the customer may be vulnerable. The recoveries team decides on any recovery. Words that try to instruct the agent go to the adjuster and are followed in nothing. The agent decides nothing and contacts nobody.
