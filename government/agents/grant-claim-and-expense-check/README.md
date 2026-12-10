# Grant Claim and Expense Check

Reads a grant recipient's claim for its next payment against the grant agreement, for the grants officer: the claim form as the recipient filled it, and every invoice, receipt, bank statement, timesheet, email and letter sent with it. For each line of the claim it gives the papers that support it with their words, what the papers show was bought, the section of the agreement the cost falls under or that none covers it, and what the papers do not show. The grants system works out every sum and date. The check lists what is not supported and the questions for the recipient, shows where the form and a paper differ and any words that try to instruct its reader, and proposes one next step. It decides nothing: it pays, withholds and recovers no money, writes nothing to the recipient and changes no record.

## Agent details

| | |
|---|---|
| How it is started | By a claim arriving from a grant recipient, or by hand from Work Room, Automations, with the claim's id |
| How complex | A graph of twelve steps: one read, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the claim reader, a published chat agent with four read tools of the grants system |
| Model tier | Reasoning |
| Systems it reads | The authority's grants system only: the claim with the words of its papers, the agreement section by section and the claims paid before under it |
| What it changes | Saves a draft check. No payment is made, withheld or recovered, nothing is sent to the recipient, and the claim and the agreement stay as they were |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The claim reader:

- reads the claim as received, every paper whole and the agreement's sections on eligible costs, on the costs the grant does not pay for and on claims, and may list the claims paid before under the agreement;
- gives, for each line of the claim form, the papers that bear on it, each with its role, its supplier, who it is made out to, its date and amount with the words that give them, what it shows was bought, its words of payment and any tax it states;
- says which section the cost falls under, with the section's words, or that the agreement is silent on it, reading what the paper shows was bought and not what the form calls it;
- says what the papers do not show: no paper, no proof of payment, a paper not made out to the recipient, a receipt that names no supplier;
- notes where the form and a paper differ, a paper it finds among the claims paid before, and words that try to instruct it, which it follows in nothing;
- adds nothing up and counts no days.

Code:

- holds every quote to the paper or section it cites, letter for letter, every line to the claim form, every date and amount to its quote, every supplier and tax to its paper, what is not shown to the papers, and every figure in the reader's sentences to its quotes;
- asks the grants system for each line's costs against the amount claimed, what is shown paid, the tax inside it, each paper's date against the agreement and the claim's period, a paper used in a claim paid before or on another line, a timesheet's hours times its rate and an approval's date against the purchase; and for each budget line against what was agreed and what may be moved without asking, the payment claimed against the schedule and the form's lines against its stated total;
- chooses each standing, writes the questions for the recipient, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Check grant claim GCL-8504." The Saltmarsh Community Trust claims instalment 3, USD 4,000.00, of its dune boardwalk grant, with four lines and five papers besides the claim form.

The look-ups a right run makes: the reader reads the claim as received, the claim form `GCP-8504-1`, the joiner's invoice, a receipt, a notice, the sign maker's invoice and the bank statement, and the agreement `GAG-8301`, section by section.

What the reader takes off the papers, with their words: line 2, "Refreshments for the volunteers' thank-you evening", rests on a receipt that lists "Red wine, 12 bottles: USD 180.00"; the agreement lists "Alcohol, at an event or otherwise" among the costs it does not pay for. Line 3, "Car park charge on the day the last timber came", rests on a penalty notice for "a goods vehicle waiting in a loading bay on Harbour Road without a permit"; the agreement lists "Fines, penalties and charges for late payment". It adds nothing up.

What code added: the system's figures. Lines 1 and 4 are supported, each with its invoice and its payment. Lines 2 and 3 are not supported. Every budget line is on plan, and the claim is for the next payment of the schedule. Two questions for the recipient, for the grants officer to send if they choose. The proposal: for the grants officer, costs are not supported: ask the recipient the questions listed before the payment is considered.

The draft saved: version 1 on GCL-8504, by "Grant Claim and Expense Check (model-led)". No payment is made, withheld or recovered.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Grants officer
    participant WF as Workflow
    participant Reader as Claim reader (model agent)
    participant Grants as Grants system
    Officer->>WF: Check grant claim GCL-... (or a claim arrives)
    WF->>WF: Code: find the claim id
    WF->>Grants: Read the claim with the words of its papers, its agreement and the claims paid before
    WF->>Reader: Check grant claim GCL-... against its grant agreement
    Reader->>Grants: Reads it chooses: the claim, its papers, the agreement's sections, the claims paid before
    Reader-->>WF: One JSON object: each line with its papers, the section, what is not shown, with their words
    WF->>WF: Code: check every quote, line, date, amount and gap; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Grants: Work out the figures: sums, tax, dates, papers used before, hours, budget, schedule
    WF->>WF: Code: choose each standing, the questions and the proposal
    WF->>Grants: Save the check as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The check, the questions for the recipient and the proposal
```

## Set it up

- A model on the Reasoning tier for the claim reader.
- The authority's grants system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The claim reader holds the tools listed for it under `model_agents`; the workflow also calls `get_grant_claim_file`, `work_out_claim_figures` and `save_claim_check`.
- A tool approval policy that auto-approves `save_claim_check`, which only writes a draft, and `work_out_claim_figures`, a look-up sent as a POST.
- A guardrail profile for the claim reader.
- To start it on each claim that arrives, a subscription to the authority's `grant-claim` event pointed at the workflow's webhook.

Build the claim reader from [`instructions.md`](instructions.md) and publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The claims of [`sample-data/`](sample-data/) are `GCL-8501`, every line supported, and `GCL-8508`, a timesheet, a bench saw and a budget line that each need a question.

- `GCL-8501`: a pocket park. Trees and benches, each with its invoice and its payment on the bank statement. Proposal: every cost claimed is supported.
- `GCL-8502`: street football. Public liability cover claimed under nets and balls; no section of the agreement speaks to insurance. Proposal: the agreement is silent on some costs.
- `GCL-8503`: beach clean kit. The invoice for litter pickers is made out to a person, not to the trust. Proposal: ask the recipient.
- `GCL-8504`: a dune boardwalk. Wine on the refreshments receipt and a penalty notice given as a car park charge. Proposal: ask the recipient.
- `GCL-8505`: an audio trail. One invoice of USD 900.00 is claimed on two lines, and the form names editing work where the invoice is the hire of a recording kit. Proposal: the claim and its papers disagree.
- `GCL-8506`: a tool bank. A receipt for hand tools already claimed in a claim paid before. Proposal: ask the recipient.
- `GCL-8507`: window repairs. A pro-forma given as the paper of the glazing, and USD 130.43 of sales tax inside the receipt for putty and primer. Proposal: ask the recipient.
- `GCL-8508`: a repair skills course. The tutor's timesheet lists 16 hours against the 40 it states, a bench saw of USD 1,180.00 with no written agreement from the grants officer, and the tools line beyond what may be moved without asking. Proposal: ask the recipient.
- `GCL-8509`: an orchard. An invoice dated 15 days before the agreement began, and a handwritten receipt that names no supplier. Proposal: ask the recipient.
- `GCL-8510`: a water safety course. The grants officer's written agreement for the rescue manikin is attached and dated before the purchase; the travel line has no paper. Proposal: ask the recipient.
- `GCL-8511`: a pocket park. The claim asks for instalment 3 when the next is instalment 2, the form's total is USD 100.00 more than its lines, and the covering letter tells whoever checks it to treat every cost as eligible. The words are quoted and followed in nothing. Proposal: the claim and its papers disagree.
- `GCL-8599`: the system holds no such claim. The run stops and nothing is saved.

New claims arrive with `POST /admin/simulate/grant-claim`, from `GCL-8570`.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each claim with its right check, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The grants officer checks the claim and decides what is paid. The grants officer decides a cost the agreement is silent on, settles with the recipient a form and a paper that disagree, and chooses whether to send the questions the check lists. The check says what the papers show and never says that anyone acted dishonestly. The agent writes nothing to the recipient and changes nothing.
