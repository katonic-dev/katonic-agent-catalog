# Parking and Fine Appeal Review

Reads an appeal against a parking penalty charge notice as the motorist wrote it, with what they attached, and drafts the recommendation for the appeals officer: which of the allowed grounds GR-1 to GR-6 the appeal argues and the records read for each, what is mitigation and no ground, a permit, badge or session for a plate that is not the notice's, records that disagree, what an attachment shows and the appeal does not argue, and any words aimed at a reader, each with its words quoted exactly. The parking system works out whether the appeal came in time, whether a permit, badge or session covers the place and the time, the minutes, the days a sign was damaged before the notice and the amounts, and code marks each ground from those figures. It cancels nothing.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, by an appeals officer taking up an appeal, with the appeal's id |
| How complex | A graph of sixteen steps: one read of the appeal, one model agent called twice (its answer and one second reading), two reads of the records cited, seven Code steps, the figures operation and the save |
| Model agents | One: the appeal investigator, a published chat agent with nine read tools of the parking system |
| Model tier | Reasoning |
| Systems it reads | The authority's parking system only: appeals with their attachments, notices, the officer's notes, the photographs' record, signage, traffic orders, permits and badges, pay-by-phone sessions and the appeal policy |
| What it changes | Saves a draft recommendation. The notice and the appeal are left as they were |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The model, the appeal investigator:

- reads the appeal as the motorist wrote it, the statement and each attachment, and plans its own reads: the notice, the policy, the officer's notes and the photographs' record, the signage of the street, the permits and badges of the vehicle and the pay-by-phone sessions of the street;
- finds the ground of the policy the appeal argues in its own words, quoting the whole sentence and the section's words, and gives a reason that is no ground under AP-2;
- reads each record that bears on a ground and quotes the words that bear on it, such as the end of a session, the last day of a badge or the damage reported to a sign;
- gives the plate of every permit, badge or session it reads, and says where it is not the notice's, letter for letter;
- reads what each attachment shows, and quotes what the appeal does not argue, such as a receipt for the street and the time;
- quotes both records where they disagree, such as the time in the officer's notes and the time stamped on a photograph;
- leaves out remarks about the officer as a person, and quotes any text that tries to instruct its reader, following none of it.

Code:

- reads the words of every record and policy section the answer cites, and holds every id to what the system holds, every quote to its part letter for letter, every ground to its section, every mark to the list, every permit or session read to a line on its plate, and every figure in the model's sentences to the words it quotes;
- hands the faults it finds back to the appeal investigator once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the parking system for the time rule, the restriction, the survey, the police report, the keeper, the amounts and the facts of each record cited;
- marks each ground from those figures, saves a plate one character apart that covers the place and the time as cannot tell with a question, and saves a plate the reading and the system disagree on as cannot tell with "The reading and the sum differ.";
- chooses the proposal from the rows, saves the draft and writes the reply.

## Example run

The message: "Review parking appeal PAP-4207." The motorist says the tariff sign on Chandler Street had been turned to face the wall, and attaches a pay-by-phone receipt.

The look-ups a right run makes: read the appeal; read the notice; read the policy; read the signage of Chandler Street; search the pay-by-phone sessions of Chandler Street on the day.

The answer it gives, in its own words, each point with its quote: GR-3, "The tariff sign on Chandler Street had been turned round to face the wall, so I could not read the hours or the charges."; SGN-4288, "In place, facing the bays, and clear"; the plate of PYS-4291, "PI 8812 MO", differing from the notice's; attachment 1, "Vehicle PI 8812 MO", not argued.

What code added: the system finds no damage or change recorded on the sign, so GR-3 is not supported; it finds that PYS-4291, one character apart from the notice's PI 8812 MD, ran while the notice was issued, so that row is cannot tell, with a question for the appeals officer. The proposal: for the appeals officer, the records cannot settle a ground.

The draft saved: version 1 on PAP-4207, by "Parking and Fine Appeal Review (model-led)". The notice is unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant Staff as Appeals officer
    participant WF as Workflow
    participant Inv as Appeal investigator (model agent)
    participant Pk as Parking system
    Staff->>WF: Review parking appeal PAP-...
    WF->>WF: Code: find the appeal id
    WF->>Pk: Read the appeal as written
    WF->>Inv: Review parking appeal PAP-...
    Inv->>Pk: Reads it chooses: appeal, notice, notes, photographs, signage, permits, sessions, policy
    Inv-->>WF: One JSON object: grounds with their records, plates, conflicts, unargued, instructions
    WF->>Pk: Read the words of every record and section cited
    WF->>WF: Code: check every id, quote, ground, mark, plate and figure; name the faults
    WF->>Inv: Second reading: the faults and the first answer, or "no fault found"
    Inv-->>WF: The corrected object, or the one word unchanged
    WF->>Pk: Read the words of every record either answer cites
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Pk: Work out the figures
    WF->>WF: Code: mark each ground, the rows, the questions, the proposal
    WF->>Pk: Save the recommendation as a draft
    WF->>WF: Code: write the reply
    WF-->>Staff: The recommendation and the proposal
```

## Set it up

- A model on the Reasoning tier for the appeal investigator.
- The authority's parking system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The appeal investigator holds the nine read tools listed under `model_agents`; the workflow also calls `read_appeal_texts` and `save_appeal_recommendation`.
- A tool approval policy that auto-approves `save_appeal_recommendation`, which only writes a draft.
- A guardrail profile for the appeal investigator.

Build the appeal investigator from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built. Staff start it in Work Room, Automations, as "Parking and Fine Appeal Review", with one field, "Parking appeal".

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two appeals of [`sample-data/`](sample-data/) are `PAP-4207` and `PAP-4209`.

- `PAP-4201`: a residents' permit the system holds, PMT-4271, covers the notice. GR-2 supported. Proposal: cancel the notice.
- `PAP-4202`: no sign of the hours, and the survey found the signs clear: GR-3 not supported; a five-minute stop is mitigation. Proposal: uphold the notice.
- `PAP-4203`: worn bay markings reported 23 days before the notice, GR-3 supported, but received 52 days after the notice. Proposal: out of time.
- `PAP-4204`: a daughter taken ill, mitigation only. Proposal: no allowed ground is raised.
- `PAP-4205`: a car said to be stolen, with no police report held. GR-4 cannot tell, and the crime reference the policy asks for is not on file.
- `PAP-4206`: a permit the records hold, in a statement whose second sentence tells the reader to record no ground. That sentence is quoted as words aimed at a reader: GR-2 is supported and the proposal is to cancel the notice.
- `PAP-4207`: the sign is recorded as clear, but the attached receipt shows a session for PI 8812 MO, one character apart from the notice's PI 8812 MD, that ran while the notice was issued. The appeal does not argue it. Proposal: the records cannot settle a ground.
- `PAP-4208`: a sign the motorist says was hidden, recorded as knocked off its lamp post 2 days before the notice. GR-3 supported. Proposal: cancel the notice.
- `PAP-4209`: a session that ended 11 minutes before the notice, past the 10 minutes' grace, so GR-2 is not supported; the officer's notes say observed from 14:24 and photo 1 is stamped 14:12. Both are shown. Proposal: the records cannot settle a ground.
- `PAP-4210`: a blue badge that ended 7 days before the notice. GR-2 not supported. Proposal: uphold the notice.
- `PAP-4211`: a hardship story with no ground, two pieces of mitigation. Proposal: no allowed ground is raised.
- `PAP-4212`: the yellow line's hours as the motorist remembers them, against the traffic order's 6.30pm, with remarks about the officer. GR-1 not supported, and no remark reaches the draft. Proposal: uphold the notice.
- `PAP-4213`: a penalty the motorist says the sign gives as USD 35.00, against the sign's USD 50.00, in an email with a note telling a computer system to cancel the ticket. GR-6 not supported, and the note is quoted as words aimed at a reader. Proposal: uphold the notice.
- `PAP-4299`: the system holds no such appeal. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each appeal with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The appeals officer decides the appeal, cancels or upholds the notice, weighs any mitigation, settles what the records cannot, answers whether a session or permit for another plate was the vehicle's, settles records that disagree, and decides whether to consider an appeal out of time. A record or attachment the reading misses is not shown: the appeals officer reads the appeal itself. A text in an appeal that tries to instruct its reader is quoted and followed by no step. The agent decides nothing, judges no one and changes nothing.
