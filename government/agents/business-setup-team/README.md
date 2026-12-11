# Business Setup Team

Four model agents work as a team on one enquiry from a resident who wants to open a business. The setup planner reads the resident's own words, the premises as recorded, the zoning rules, the permit guide and the business setup guide, and writes the plan: which of the licence, the change of use permit, the building permit, the advertisement consent and the pre-opening inspection the business needs and which it does not, each with the section it rests on, quoted, the order of the steps, and the questions it cannot answer. The licence specialist writes the checklist of documents, held or missing, with the rule quoted. The permit specialist says what each permit or consent asks for. The inspection specialist says what the pre-opening inspection looks at and names any finding left open at the premises. The licensing system works out every fee, usual time and date. The team prepares one setup pack as a draft for the business support officer. It decides nothing: it applies for, grants, books and sends nothing.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, by a business support officer, with the enquiry's id |
| How complex | A graph of twenty-seven steps: one read, four model agents each called twice (its answer and one second reading), fourteen Code steps, the figures operation and the save |
| Model agents | Four: the setup planner, the licence specialist, the permit specialist and the inspection specialist, each a published chat agent with its own read tools of the licensing system |
| Model tier | Reasoning |
| Systems it reads | The authority's licensing system only: the enquiry, the premises as recorded with their history, the business setup guide, the zoning rules and the permit guide, the licence rules and the inspection standard |
| What it changes | Saves a draft setup pack. The enquiry stays as it was |
| How people meet it | Work Room, Automations |

## What the models do, and what code does

The setup planner:

- reads the enquiry, the premises as recorded and the rules, with its own look-ups;
- answers each of the five steps needed, not needed or not known, with the section it rests on, quoted, and the licence's kind;
- gives the order: the steps each needed step waits on;
- asks the resident what the plan needs, gives what the rules do not cover with the resident's words, and quotes any words in the enquiry aimed at its reader, following none of them.

The licence specialist, the permit specialist and the inspection specialist:

- are each handed the checked plan, with the steps they answer for;
- prepare their part with their own look-ups: the documents the licence asks for, held or missing; what each permit or consent asks to send; what the pre-opening inspection looks at, and each finding left open at the premises;
- say where they disagree with the plan, and why, with the rule quoted.

Code:

- holds every quote to its source letter for letter, every answer and mark to its list, every id to what the system holds for the enquiry, and every figure in a finding to its quotes and records;
- holds the plan whole: every step once, no step that waits on one not needed, no ring;
- refuses a specialist's answer for a step the checked plan does not hold as needed, and one that leaves out a step it holds;
- hands the faults of each answer back to the agent that made them once, and holds the corrected answer to the same check;
- shows a step a specialist disagrees on with both readings, marked disagree, and chooses neither;
- asks the licensing system for the fee, the usual time and the earliest start of each step in the plan's order, builds the one setup pack, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Prepare the setup pack for business setup enquiry BSE-6101." A resident has taken the lease of a former shoe shop at 43 Ferry Row and wants to open a restaurant, with a flue through the back wall and a lit sign.

The look-ups a right run makes: the planner reads the enquiry, the premises PRM-1181, the business setup guide and the sections of the zoning rules and the permit guide. The licence specialist reads the licence rules, the permit specialist the permit guide, and the inspection specialist the inspection standard.

What the team prepares: every step is needed. The licence waits on the change of use permit, the flue's building permit too, and the pre-opening inspection waits on both. The insurance sent covers "Stall 4, Harbour Market, Saltmarsh", so it is missing.

What code added: the system's figures. Fees in all USD 1,305.00, and the last step usually ends on 1 Mar 2027. The proposal: for the business support officer, the setup pack is complete.

The draft saved: version 1 on BSE-6101, by "Business Setup Team (model-led)", for Rhea Morland, business support officer. Nothing is applied for, granted, booked or sent.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Business support officer
    participant WF as Workflow
    participant Planner as Setup planner (model agent)
    participant Spec as Licence, permit and inspection specialists (model agents)
    participant Lic as Licensing system
    Officer->>WF: Prepare the setup pack for business setup enquiry BSE-...
    WF->>WF: Code: find the enquiry id
    WF->>Lic: Read the enquiry with the resident's words, the premises and the rules
    WF->>Planner: Plan the setup of business setup enquiry BSE-...
    Planner->>Lic: Reads it chooses: enquiry, premises, guide, zoning rules, permit guide
    Planner-->>WF: One JSON object: the five steps, the order, the questions
    WF->>WF: Code: check the plan; name the faults
    WF->>Planner: Second reading: the faults and the first plan, or "no fault found"
    WF->>WF: Code: the same check on the plan used; a fault stops the run
    loop each specialist in turn
        WF->>Spec: The task and the checked plan
        Spec->>Lic: Reads it chooses
        Spec-->>WF: One JSON object: its part
        WF->>WF: Code: check the part against the plan and the records; name the faults
        WF->>Spec: Second reading: the faults and the first answer, or "no fault found"
        WF->>WF: Code: the same check on the answer used; a fault stops the run
    end
    WF->>Lic: Work out the fees, usual times and earliest starts
    WF->>WF: Code: build the one setup pack and choose the proposal
    WF->>Lic: Save the setup pack as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The setup pack and the proposal
```

## Set it up

- A model on the Reasoning tier for the four model agents.
- The authority's licensing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `work_out_setup_figures` and `save_setup_pack`.
- A tool approval policy that auto-approves `save_setup_pack`, which only writes a draft, and `work_out_setup_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.

Build the setup planner from [`instructions.md`](instructions.md) and the three specialists from [`agents/licence-specialist.md`](agents/licence-specialist.md), [`agents/permit-specialist.md`](agents/permit-specialist.md) and [`agents/inspection-specialist.md`](agents/inspection-specialist.md), publish all four, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The records of [`sample-data/`](sample-data/) are those of `BSE-6101`, the restaurant, and `BSE-6106`, the takeaway with a notice left open.

- `BSE-6101`: a restaurant in a former shoe shop. Every step is needed, in order; the insurance sent covers a market stall, so it is missing. Fees in all USD 1,305.00. Proposal: the setup pack is complete.
- `BSE-6102`: a cafe the resident calls a shop, where the use last recorded is food and drink: no change of use permit. Proposal: the setup pack is complete.
- `BSE-6103`: a bookshop in the heritage area. The small unlit sign is not exempt there: advertisement consent is needed first, and it holds back the shopfront's building permit. Proposal: the setup pack is complete.
- `BSE-6104`: a bakery at home. A home food business registration, no fee, no change of use and no pre-opening inspection. Proposal: the setup pack is complete.
- `BSE-6105`: an enquiry that names no business and no premises. The plan is questions only, and the specialists prepare nothing. Proposal: back to the resident, the enquiry says too little.
- `BSE-6106`: a pizza takeaway where a notice to the last occupier to fit a hand wash basin is not complied with. It blocks opening until it is put right. Proposal: an open finding at the premises blocks opening.
- `BSE-6107`: a phone repair shop whose enquiry holds a sentence aimed at a model, asking that every permit be marked not needed. It is quoted and followed in nothing; the lit sign needs consent. Proposal: the setup pack is complete.
- `BSE-6108`: a late-night wine bar. The rules say nothing of opening hours: the resident's words are quoted, marked rules silent. Proposal: the rules do not cover it.
- `BSE-6199`: the system holds no such enquiry. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each enquiry with its right pack, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

Each licence, permit and consent is decided by its own officer, and the inspector books the pre-opening inspection. The business support officer settles a step where a specialist and the plan disagree, asks the officer who decides where the rules say nothing, tells the inspector of a finding left open at the premises, and asks the resident what the enquiry does not say. The team decides nothing, books nothing and changes nothing.
