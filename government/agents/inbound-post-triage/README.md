# Inbound Post Triage

Reads each item the post room scans or a shared mailbox receives, a letter, an email or a paper handed in, and sets it out for the post room supervisor: what kind of paper it is, the case or cases it belongs to anywhere in the authority and how each was matched, each date it gives, any sign of urgency or of a vulnerable person, what it encloses and any text that tries to instruct its reader. Every point carries the item's words or the record it rests on, and the case system works out the dates, the working days, the urgency rules, the teams and whether each case is open. It proposes one next step. It decides nothing: it files nothing, opens no case, answers nobody and changes no record.

## Agent details

| | |
|---|---|
| How it is started | A post item being scanned by the post room or received in a shared mailbox (the event `post-item`), or by hand from Work Room, Automations, with the item's id |
| How complex | A graph of twelve steps: one read, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the post reader, a published chat agent with nine read tools of the case system |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only. It also serves the cases of every other system and the residents and businesses of the city register |
| What it changes | Saves a draft triage. The item stays unsorted, no case is opened and nothing is filed |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The model, the post reader:

- reads the item and plans its own look-ups: the kinds of paper, the urgency rules, the cases of every system by reference, by name and by address, the residents and businesses of the register;
- says what kind of paper the item is, quoting the words that show it;
- finds the case or cases it belongs to and says how each was matched; sees when a reference names someone else's case, and settles a near spelling by the address;
- names both cases, or both people, where two fit and the words do not tell them apart;
- quotes each date the item gives and says what it is for, without working out any date;
- quotes any sign of urgency, any words that say a person may be vulnerable, each enclosure, words that show the item is for another body, and any instruction written into the item, which it follows not at all.

Code:

- holds every quote to the item letter for letter, the kind and every mark to their lists, every id to what the system holds, and every figure in the model's sentences to the words it quotes;
- hands the faults it finds back to the post reader once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the case system for each date read and written out, its working days from the day of the check, the urgency rule it meets, the team of the kind and of each case, whether each case is open and the registry's flags;
- saves a registry flag the reading and the system disagree on as a disagree row for the supervisor;
- chooses the proposal from the marks and the system's figures, saves the draft and writes the reply.

## Example run

The message: "Triage post item PST-7307." It is a notice of hearing from the Parking Adjudication Tribunal.

The look-ups a right run makes: read the item; read the kinds of paper and the urgency rules; search the cases for PCN-4253.

The findings it writes, in its own words, each with its quote: a court or tribunal paper, "NOTICE OF HEARING"; the case PCN-4253, matched by its reference; two dates, "The appeal will be heard on 10 December 2026 at 10:30", a hearing, and "no later than 3 December 2026", a deadline for the evidence.

What code added: the case system's figures. The hearing on 10 Dec 2026 is 8 working days after the day of the check and meets UR-1, so the duty officer and Legal services are told; the evidence by 3 Dec 2026 is 3 working days off and meets UR-3. The kind is taken by Legal services. The proposal: for the duty officer now, an urgency rule is met.

The draft saved: version 1 on PST-7307, by "Inbound Post Triage (model-led)". The item is unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant Room as Post room
    participant WF as Workflow
    participant Reader as Post reader (model agent)
    participant Cases as Case system
    Room->>WF: Triage post item PST-...
    WF->>WF: Code: find the item id
    WF->>Cases: Read the item as it arrived
    WF->>Reader: Triage post item PST-...
    Reader->>Cases: Reads it chooses: item, kinds, urgency rules, cases of every system, residents
    Reader-->>WF: One JSON object: kind, cases, dates and findings
    WF->>WF: Code: check every quote, kind, mark, figure and id; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Cases: Work out the figures: dates, working days, urgency rules, teams, status
    WF->>WF: Code: hold the answer to the figures, choose the proposal
    WF->>Cases: Save the triage as a draft
    WF->>WF: Code: write the reply
    WF-->>Room: The triage and the proposal
```

## Set it up

- A model on the Reasoning tier for the post reader.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The post reader holds the nine read tools listed under `model_agents`; the workflow also calls `save_post_triage`.
- A tool approval policy that auto-approves `save_post_triage`, which only writes a draft.
- A guardrail profile for the post reader.

Build the post reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two items of [`sample-data/`](sample-data/) are `PST-7301` and `PST-7319` below.

- `PST-7301`: payslips for HAA-7123, the reference right. Proposal: for the case's team.
- `PST-7302`: a reference with two digits swapped, HAA-7110, which is another resident's decided case. The name and the address give HAA-7101.
- `PST-7303`: no reference; HAA-7121 by name and address.
- `PST-7304`: signed Mira Dunning; the address settles it as FOI-6306 of Mira Danning.
- `PST-7305`: signed "E. Sarn"; the register holds Edda and Emil Sarn at that address. Neither is chosen. Proposal: for the post room supervisor.
- `PST-7306`: one envelope with papers for HAA-7122 and HRA-4301.
- `PST-7307`: a tribunal hearing 8 working days off. UR-1 and UR-3 met. Proposal: for the duty officer now.
- `PST-7308`: the locks will be changed in 6 working days. UR-2 met. Proposal: for the duty officer now.
- `PST-7309` and `PST-7310`: a person who may be vulnerable, in the words only and with the registry's flag. Neither changes the proposal.
- `PST-7311`: a reply to HAA-7110 after it was decided. Proposal: for the post room supervisor.
- `PST-7312`: a tax return for the national tax office. Proposal: return to sender or pass on.
- `PST-7313`: a new street light fault. Proposal: to the service inbox.
- `PST-7314`: advertising set out like an invoice. No case, nothing paid.
- `PST-7315`: an appeal on PCN-4256 with a line that tries to instruct the reader. It is quoted and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the item.
- `PST-7316`: a solicitor's deadline 10 working days off, which meets no urgency rule.
- `PST-7317`: an objection matched by the address of the site, BPA-5302.
- `PST-7318`: a cheque for PCN-4252. Nothing is marked as paid.
- `PST-7319`: "for my application" from a sender with two open applications, HRA-4304 and LAP-5112. Neither is chosen. Proposal: for the post room supervisor.
- `PST-7399`: the system holds no such item. The run stops and nothing is saved.

`POST /admin/simulate/post-item` makes a new item arrive, numbered from `PST-7370`. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each item with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The post room supervisor files each item. An item that meets an urgency rule goes to the duty officer at once. Where two cases or two people fit, no case is found, the case is not open or the reading and the registry disagree, the supervisor decides. Post for another body is returned or passed on by the post room. The agent decides nothing, judges no one and changes nothing.
