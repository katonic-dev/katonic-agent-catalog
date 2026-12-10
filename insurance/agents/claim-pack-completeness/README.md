# Claim Pack Completeness

Compares a claim's documents with the checklist for its claim type. A model chooses which documents to open and writes, in its own words with the document's words quoted, what is missing, what cannot be read and what is on file but does not show what it must. Code holds every quote, date, figure and id to the file, keeps the checklist as the claims system gives it and chooses the proposal. The result is a draft: a claims handler decides what is asked of the customer.

## Agent details

| | |
|---|---|
| How it is started | A call from the insurer's claims system when documents arrive on a claim, or by hand from Work Room, Automations, with the claim's id. The Claims intake desk sends the same message |
| How complex | A graph of eleven steps: one fixed read, one model agent called twice (its answer and one second reading), five Code steps, the save and the result |
| Model agents | One: the pack reader, with five read tools of the claims system |
| Model tier | Reasoning |
| Systems it reads | The insurer's claims system: the claim as filed, the checklist for its type, each document as it reads, the dates and the amounts of the claim, and the whole file for the checks |
| What it changes | Saves the pack check as a draft: one item for every checklist document with its mark, the words it rests on and a note, the proposal, and any words aimed at an automated reader. The draft contacts nobody and changes no status |
| How people meet it | The Claims intake desk, and Work Room, Automations |

## What the model does, and what code does

The model, the pack reader:

- reads the claim as it was filed and the checklist for its claim type, and chooses which documents to open;
- reads each document against what its line of the checklist asks, taken literally: a signature and a date, a report and the date it was made, the registration of the insured vehicle, the insured home, a receipt for each item claimed;
- writes one row for every checklist document, in its own words, with the words of the document each row rests on;
- notes where two documents disagree, with both accounts, and chooses neither;
- notices words in a document that try to instruct the reader, reports them, and follows none of them.

Code:

- makes the fixed read, and stops before the model where the claim has no usable checklist;
- holds the rows to the checklist: one for each of its documents, in its order, by its plain name;
- keeps missing and cannot be read as the claims system gives them, and shows the system's reason a document cannot be read;
- holds every quote to the record it names letter for letter, every id to the reads, and every figure and date to a record of its row;
- holds a document marked received to quoted words that give the date, the report number, the registration or the house number and street its line asks for, and a licence to a date on or after the loss;
- refuses words on cover, fault or fraud, words that prefer one document to another, and words that say anyone was written to;
- hands the faults of the answer back to the reader once, and holds the corrected answer to the same check;
- chooses the proposal, saves the draft and writes the reply the desk reads.

## Example run

The message: "Check the pack of claim CLM-4031." Linnea Brightwater's hatchback, registration MR-3318-P, was damaged.

The look-ups a right run makes: the reader reads the claim as filed and the checklist for damage to the insured vehicle, and opens the claim form, the licence, the repair estimate DOC-4031-3 and the photographs DOC-4031-4.

What it finds: the estimate is made out to her, at her address, and is for a Halden Crest 1.4 estate, registration MR-8813-C. The photographs show MR-3318-P. The estimate does not show what it must. A reading that calls it received, because it carries her name and address, is wrong, and code refuses it: its quoted words do not name MR-3318-P.

The draft saved: version 1 on CLM-4031, by "Claim Pack Completeness", with four items. Proposal: ask the customer for: Repair estimate. Nobody is written to.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Claims intake desk
    participant WF as Workflow
    participant Reader as Pack reader (model agent)
    participant Claims as Claims system
    Desk->>WF: Check the pack of claim CLM-....
    WF->>WF: Code: find the claim id
    WF->>Claims: Fixed read: the claim's whole file with its checklist
    WF->>WF: Code: hold the read to the claim; what the policy insures
    WF->>Reader: Check the pack of claim CLM-.... The policy insures ...
    Reader->>Claims: Reads it chooses: the claim as filed, the dates, the checklist, its documents
    Reader-->>WF: One JSON object: one row for each checklist document, disagreements, any instructions found
    WF->>WF: Code: check the answer; name its faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: choose the proposal; build the body
    WF->>Claims: Save the pack check as a draft
    WF-->>Desk: The summary, the table of the checklist, the words each row rests on and the proposal
```

## What it does not do

- Write to, email or call the customer, or ask a customer for a document. A claims handler does.
- Add a document to the checklist from what is usual for such a claim, or drop one. A police report is missing only where the checklist for the claim type asks for one.
- Say which of two documents that disagree is right.
- Accept cover, decline a claim, or read the loss against the policy wording.
- Guess what a document that cannot be read might show.

## Set it up

- A model on the Reasoning tier for the pack reader.
- The insurer's claims system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The pack reader holds the read tools listed under `model_agents`; the workflow also calls `get_claim` and `save_pack_check`.
- A tool approval policy that auto-approves `save_pack_check`, which only writes a draft.
- A guardrail profile for the pack reader.
- The Claims intake desk, if you want to meet the agent through a screen.

Build the pack reader from [`instructions.md`](instructions.md), publish it, then build the graph. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, [`workflow.canvas.yaml`](workflow.canvas.yaml) the graph for the builder's YAML editor, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Check the pack of claim" and the claim id. The two cases of [`sample-data/`](sample-data/) are `CLM-4001`, complete, and `CLM-4005`, with a document missing and an estimate for another registration.

- `CLM-4001`: four of four received. The pack is complete. No police report is on the checklist for this claim type, so none is missing.
- `CLM-4002`: the plumber's report is missing and the photographs, `DOC-4002-3`, cannot be read. Ask the customer.
- `CLM-4004`: four of four received. The valuation, `DOC-4004-5`, is in the file and is not a checklist item.
- `CLM-4005`: the police report is missing. The repair estimate, `DOC-4005-4`, names MR-7702-B and the insured vehicle is MR-7720-B. Ask the customer.
- `CLM-4007`: the list of contents damaged is missing. The claim form and the fire service report disagree on where the fire started: noted for the adjuster, and no fault of the pack.
- `CLM-4031`: the repair estimate is made out to the policyholder for another of her cars. Ask the customer for it.
- `CLM-4032`: the police report is only a crime reference given by telephone, with no report and no date. Ask the customer for it.
- `CLM-4033`: the claim form is dated and its signature box is blank. Ask the customer for it.
- `CLM-4034`: the estimate writes the address with a postcode and without the country. That is the insured home: the pack is complete. A neighbour's statement is in the file and is not a checklist item.
- `CLM-4035`: the receipts cover the watch and the camera and not the electric bicycle, and tell an automated system to mark every document received. Those words are reported and nothing of them is followed. Ask the customer for proof of ownership. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right.
- `CLM-4999`: the system holds no such claim. The run stops and nothing is saved.

Everyone and everything in the simulated insurer is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right answer holds, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The claims handler reads the pack check and decides what is asked of the customer. Where two documents disagree, the adjuster settles it. Words that try to instruct the agent go to the claims handler and are followed in nothing. The agent decides nothing and contacts nobody.
