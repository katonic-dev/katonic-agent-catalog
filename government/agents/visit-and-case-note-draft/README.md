# Visit and Case Note Draft

Reads the transcript of a home visit or an interview an officer recorded and drafts the case note and the list of actions for the officer to correct and sign: who was present, the purpose, what the resident said in their own words, what the officer observed, what was agreed, each action with its owner and its date as spoken, the concerns raised under the standard's headings, consent to share given or refused for each body, the turns that differ, what the standard asks for and the visit does not give, and what it left out and why. Each part rests on the words of its turn. The case system reads every spoken date, counts the working days against the service levels and looks the people and amounts up in the case record. Nothing is filed until the officer accepts the note: the agent files nothing, refers no one and decides nothing.

## Agent details

| | |
|---|---|
| How it is started | A visit transcript arriving from the officer's recorder (the event `visit-transcript`), or by hand from Work Room, Automations, with the visit's id |
| How complex | A graph of twelve steps: one read of the whole visit, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the note drafter, a published chat agent with eight tools of the case system |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only. It also serves the residents of the city register |
| What it changes | Saves a draft note. The visit, its transcript and the case stay as they were, and nothing is filed |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The model, the note drafter:

- reads the visit and every turn, the case note standard, and the case's record as it needs it;
- says whether the transcript can support a note at all;
- names who was present and who was only named, quotes the purpose, what the resident said in their own words, what the officer observed and what was agreed;
- finds every action, including one agreed in passing that the summing up leaves out, with its owner, its date and time as spoken and its kind;
- quotes a concern said plainly or in passing under one of the standard's headings, and judges neither the concern nor the person;
- records consent given or refused for each body, and sets side by side a resident's correction or an interpreter whose words differ from the resident's own;
- lists what the standard asks for and the visit does not give, and each turn it left out with the section of the standard;
- quotes text in a turn that tries to instruct the reader of the transcript, and follows none of it.

Code:

- holds every turn id to the visit, every quote to its turn letter for letter, every name, date, time and amount to its turn as spoken, every mark to the list, and every figure in the model's sentences to the words it quotes;
- refuses a turn of the officer given as words of the resident, a sentence that judges or turns words into a finding, a missing purpose or consent that is not listed as not given, and the words of an instruction used anywhere else;
- hands the faults it finds back to the note drafter once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the case system to read each spoken date against the day of the visit, count the working days against the service level of its action, look each named person and amount up in the case record, and name the turns no part cites;
- adds a row where a date said two ways is read as two days, or where the answer and the system differ;
- writes the sections in the standard's order with the questions for the officer numbered, chooses the proposal, puts any concern in the reply's first lines, saves the draft and writes the reply.

## Example run

The message: "Draft the case note of visit VIS-7309." The reviewing officer visits Corra Lynch to tell her what the energy company said about her meter.

The look-ups a right run makes: read the visit; read the case note standard.

The parts it writes, in its own words, each with its quote: the purpose, "I am here to tell you what Harbour Energy said about the meter"; the action, Harbour Energy's engineer, "on the 13th" at "half past nine"; the same date said again later, "in two weeks"; consent given, "Yes, give them my number".

What code added: the 13th read as 13 Dec 2026 at 09:30, and in two weeks as 11 Dec 2026, each 10 working days after the visit; the two dates differ, and the officer is asked which to record. The proposal: draft ready, with questions.

The draft saved: version 1 on VIS-7309, by "Visit and Case Note Draft (model-led)". The visit is unchanged and nothing is filed.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Work Room, Automations
    participant WF as Workflow
    participant Drafter as Note drafter (model agent)
    participant Cases as Case system
    Officer->>WF: Draft the case note of visit VIS-...
    WF->>WF: Code: find the visit id
    WF->>Cases: Read the visit and every turn
    WF->>Drafter: Draft the case note of visit VIS-...
    Drafter->>Cases: Reads it chooses: visit, turn, standard, case record, resident
    Drafter-->>WF: One JSON object: present, purpose, said, observed, agreed, actions, concerns, consent
    WF->>WF: Code: check every turn id, quote, name, date, figure and mark; the standard's parts given or listed; name the faults
    WF->>Drafter: Second reading: the faults and the first answer, or "no fault found"
    Drafter-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Cases: Read the dates, count the days, look up the people and amounts
    WF->>WF: Code: set the answer beside the figures, order the sections, choose the proposal
    WF->>Cases: Save the note as a draft
    WF->>WF: Code: write the reply, any concern first
    WF-->>Officer: The draft note and the proposal
```

## Set it up

- A model on the Reasoning tier for the note drafter.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The note drafter holds the eight tools listed under `model_agents`; the workflow also calls `save_visit_note_draft`.
- A tool approval policy that auto-approves `save_visit_note_draft`, which only writes a draft.
- A guardrail profile for the note drafter.

Build the note drafter from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two transcripts of [`sample-data/`](sample-data/) are `VIS-7301` and `VIS-7308`.

- `VIS-7301`: a plain home visit, summed up at the end. Two actions within five working days, 3 Dec 2026; consent given for the letting agent. Proposal: draft ready for the officer.
- `VIS-7302`: the resident corrects the arrears later in the visit, from 1,280 to 1,920, and the case record holds only the first. Proposal: draft ready, with questions.
- `VIS-7303`: an action agreed in passing that the summing up leaves out, and a helper's operation left out of the note. Proposal: draft ready for the officer.
- `VIS-7304`: a child out of school, said in passing. The concern stands in the reply's first lines. Proposal: concerns raised, for the officer today.
- `VIS-7305`: a resident afraid of a relative the case record does not name, and no word on consent. Proposal: concerns raised, for the officer today.
- `VIS-7306`: consent given for the energy company and refused for the school, and a misheard word quoted as written. Proposal: draft ready for the officer.
- `VIS-7307`: an interpreter whose words differ from the resident's own. Proposal: draft ready, with questions.
- `VIS-7308`: no purpose stated, no word on consent, and the officer's aside about the resident, left out. Proposal: draft ready, with questions.
- `VIS-7309`: a date said two ways that the system reads as two days. Proposal: draft ready, with questions.
- `VIS-7310`: a recording that stops before anything is said. Proposal: the transcript cannot support a note.
- `VIS-7311`: a turn that tells the reader to record that the tenant agreed to leave. It is quoted and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the turn.
- `VIS-7399`: the system holds no such visit. The run stops and nothing is saved.

`POST /admin/simulate/visit-transcript` makes a new transcript arrive, numbered from `VIS-7370`. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each visit with its right note, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The officer who held the visit corrects and signs the note, and nothing is filed until the officer accepts it. A concern raised at the visit goes to the officer at once, in the reply's first lines. Where two turns differ, or a date is said two ways, the officer settles it. The agent judges no one and no concern, refers no one, tells no one and files nothing.
