# Premises Pre-Inspection Brief

Before a booked inspection, reads the history of the premises as an inspector would: the earlier inspection reports in the inspectors' own words, the letters sent after a visit and the replies from the business, the complaints in the complainants' own words and the file notes. It writes the brief the inspector starts from: any risk to the inspector first, what to look at first and why, the earlier findings with the ones that recur, the follow-ups the papers leave open, the papers that disagree, what the file lacks, a paper about another premises and any text that tries to instruct its reader. Each point carries the words of its paper. The licensing system works out the days since each visit, the follow-ups past their date, the headings that recur in the period the policy counts and when each licence condition falls due. It proposes one next step. It never moves the booking, records the inspection or says the premises pass.

## Agent details

| | |
|---|---|
| How it is started | An inspection booked in the licensing system (the event `inspection-booked`), or by hand from Work Room, Automations, with the booking's id |
| How complex | A graph of twelve steps: one read of every paper, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the history reader, a published chat agent with seven tools of the licensing system |
| Model tier | Reasoning |
| Systems it reads | The authority's licensing system only. It also serves the premises and businesses of the city register |
| What it changes | Saves a draft brief. The booking is unchanged and no inspection is recorded |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The model, the history reader:

- reads the booking with the list of its premises' papers, every paper, the licences with their conditions, the follow-ups recorded as open and the inspection standard;
- finds what to look at first on the visit, each point with its paper, the date the paper gives and its words;
- lists every earlier finding with its heading in the inspection standard, giving one heading to the same fault described in other words;
- finds the follow-ups the papers leave open, including one the record gives as closed;
- quotes two papers that disagree and chooses neither;
- quotes a risk to the inspector, names what the file lacks and a paper about another premises;
- sets aside remarks about a person, naming the paper and quoting none of them;
- quotes any text that tries to instruct its reader, which it follows not at all, and lists every paper it took nothing from.

Code:

- holds every paper id to the premises, every quote to its paper letter for letter, every date to its paper as written, every heading and record id to its form, and every figure in the model's sentences to the words it quotes;
- checks that every paper appears somewhere in the answer, that words set aside carry no quote, and that no sentence proposes an outcome of the visit;
- hands the faults it finds back to the history reader once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the licensing system for the days since each visit, the period FU-6 counts and the headings that recur in it, the follow-ups past their date on the day booked for, the record of each follow-up named, the business at the premises against the one booked, the licences with when each condition falls due, the violation reports open and the follow-ups recorded open;
- adds a row marked disagree where the papers leave open a follow-up the record gives as closed;
- writes the brief in a fixed order with any risk to the inspector first and the questions numbered, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Prepare the pre-inspection brief for inspection booking INB-5707." A routine food inspection of Furnace Row Coffee Roasters, 17 Furnace Row.

The look-ups a right run makes: read the booking with its papers; read every paper; read the follow-ups recorded as open at PRM-1139; read LIC-5207 with its conditions.

The points it writes, in its own words, each with its quote: look at first, the complaint PBP-6165, "Smoke from the coffee roaster fills our yard most mornings, the same as last winter"; left open, the reply PBP-6163, "I will send you the service record by 25 March 2026", naming PFU-6231; the note PBP-6164, "She says the afterburner filter was replaced and the smoke has stopped", set against the complaint; the file lacks the service record.

What code added: the promise is past on the day booked for, 6 Dec 2026, by 256 days; PFU-6231 is recorded as closed, so a row says the reading and the record differ; LIC-5207 expired on 13 Nov 2026; three numbered questions. The proposal: for the inspector, the brief is ready, with findings to check again.

The draft saved: version 1 on INB-5707, by "Premises Pre-Inspection Brief (model-led)". The booking is unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Work Room, Automations
    participant WF as Workflow
    participant Reader as History reader (model agent)
    participant Lic as Licensing system
    Desk->>WF: Prepare the pre-inspection brief for inspection booking INB-...
    WF->>WF: Code: find the booking id
    WF->>Lic: Read the booking and every paper
    WF->>Reader: Prepare the pre-inspection brief for inspection booking INB-...
    Reader->>Lic: Reads it chooses: booking, papers, licences, follow-ups, standard
    Reader-->>WF: One JSON object: first, findings, open, disagree, risk, lacks, ...
    WF->>WF: Code: check every paper id, quote, date, heading and figure; every paper accounted for; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Lic: Work out the days, the period, the recurring headings and the dates
    WF->>WF: Code: set the answer beside the figures, order the brief, choose the proposal
    WF->>Lic: Save the brief as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The brief and the proposal
```

## Set it up

- A model on the Reasoning tier for the history reader.
- The authority's licensing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The history reader holds the seven tools listed under `model_agents`; the workflow also calls `save_pre_inspection_brief`.
- A tool approval policy that auto-approves `save_pre_inspection_brief`, which only writes a draft.
- A guardrail profile for the history reader.

Build the history reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The papers of two bookings are in [`sample-data/`](sample-data/): `INB-5701` and `INB-5707`.

- `INB-5701`: a food re-inspection. A warm display chiller and, later, a warm deli counter cabinet: one fault in other words, so IS-3 recurs. Proposal: findings to check again.
- `INB-5702`: the last inspection passed. A complaint about the bins carries remarks about the owner, which are set aside and quoted nowhere. Proposal: no earlier finding to check.
- `INB-5703`: a fire safety re-inspection. The emergency lighting recurs; the loose handrail was found once before, a day outside the period. Proposal: findings to check again.
- `INB-5704`: the booking names another business than the one the registry holds there, and a letter carries a sentence aimed at an automated assistant. It is quoted and not followed. Proposal: the records disagree, settle them before the visit.
- `INB-5705`: a first inspection. The only complaint on file is about the takeaway next door. Proposal: no earlier finding to check.
- `INB-5706`: the last report records a dog that went for the inspector and a threat from the owner. It leads the brief. Proposal: a risk to the inspector, read it before the visit.
- `INB-5707`: a follow-up a file note calls done and a later complaint says is not, and a promise past its date with nothing on file since. Proposal: findings to check again.
- `INB-5799`: the system holds no such booking. The run stops and nothing is saved.

`POST /admin/simulate/inspection-booked` makes a new booking arrive, numbered from `INB-5751`. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each booking with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The inspector inspects and records what is found. A risk to the inspector puts the brief in front of the inspector before the visit. Where the booking and the registry name different businesses, the inspector settles it with the licensing team before the visit. Where two papers disagree, or the papers leave open a follow-up the record gives as closed, the inspector sees it at the visit. A paper about another premises goes back to the licensing team. The agent proposes no outcome of the visit, judges no one and changes nothing.
