# Building Permit Review

Reads the drawing sheets, the documents and the objections of a building permit application in their own words and checks the application against the authority's building rules BR-1 to BR-9 for the building control officer: one row for each rule, with the finding, the licensing system's sums, the records it rests on and the words it quotes; each matter an objection raises, in the objector's words, with whether a building rule covers it; and the questions for the applicant. The licensing system works out every figure, margin and date. It proposes one next step. It decides nothing: it issues and refuses no permit, weighs no objection and changes no record.

## Agent details

| | |
|---|---|
| How it is started | A building permit application being submitted (the event `building-permit-application`), or by hand from Work Room, Automations, with the application's id |
| How complex | A graph of twenty-four steps: one read, four model agents each called twice (its answer and one second reading), eleven Code steps, the sums operation and the save |
| Model agents | Four, model-led: the drawings reader, with two read tools; the zoning and rules checker, with six; the objections reader, with five; and the review writer, with one |
| Model tier | Reasoning |
| Systems it reads | The authority's licensing system only. It also serves the premises of the registry and the building rules |
| What it changes | Saves a draft review. The application and its status stay as they were |
| How people meet it | The Licensing desk, and Work Room, Automations |

## What the models do, and what code does

The drawings reader, whose instructions are [`agents/drawings-reader.md`](agents/drawings-reader.md) (the same agent, with the same words, as [Permit Drawing Figures Extraction](../permit-drawing-figures-extraction/)):

- reads every drawing sheet whole and takes off the figures F-1 to F-7, each with the words it comes from, copied exactly;
- gives the plot's width and the widths across it where a site plan states them, and adds nothing up;
- notes words a reader could take for a figure, and words on a sheet that tell a reviewer what to do.

The zoning and rules checker, whose instructions are [`instructions.md`](instructions.md):

- is handed the figures, already held to the sheets' words, and the system's sums;
- plans its own look-ups: the building rules, the premises, the documents (the design and access statement, the structural note, the heritage statement, the neighbour notice) and the sheets again;
- writes, for each rule, its finding in its own words, the mark, the records it rests on and the words it quotes, and asks the applicant what the records do not settle.

The objections reader, [`agents/objections-reader.md`](agents/objections-reader.md):

- reads the neighbour notice and every objection in the objector's own words;
- sets out each matter an objection raises, with the objector's words and whether a building rule covers it, and sets beside it any words of a sheet that bear on it;
- leaves out what an objection says about a person, and quotes words aimed at a reader without following them.

The review writer, [`agents/review-writer.md`](agents/review-writer.md):

- writes five to ten sentences of summary, each resting on the ids of the findings it draws on, and decides, proposes and weighs nothing.

Code:

- holds every figure and quote to the words of its sheet, document or objection, letter for letter, every mark to the list, every id to what the system holds, and every figure in a model's sentence to a quote, a record or the system's sums;
- hands the faults of each answer back to the agent that made them once, and stops the run if the second answer still holds one;
- asks the licensing system for the plot coverage, the heights against each limit, the setbacks, the widths across the plot, the parking required, the comment period and the day each objection arrived;
- writes the "Worked out" column from the system's sentences, turns a mark the sums contradict into a disagree row that shows both, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Review building permit application BPA-5321." A householder asks to build a two-storey side extension at 13 Heron Close, a residential house.

The look-ups a right run makes: the drawings reader reads the application and its two sheets. The checker reads the building rules, the premises PRM-1149 and the design and access statement. The objections reader finds no objection. The writer reads the findings.

What the drawings reader takes off the side elevation A-321: "The ridge of the new roof is 9.4 m above finished ground level". What the checker finds in the design statement BPD-5321-1, with its words: "its ridge stands 8.6 m above the garden".

What code added: the system's sums. By the drawings, 9.4 m, over the residential limit of 9.0 m by 0.4 m. The checker marks BR-2 disagree, quotes both, chooses neither and asks the applicant which height is right. The proposal: for the building control officer, the records disagree.

The draft saved: version 1 on BPA-5321, by "Building Permit Review (model-led)", with its summary sentences and one question for the applicant. The application is unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Licensing desk
    participant WF as Workflow
    participant Reader as Drawings reader (model agent)
    participant Checker as Zoning and rules checker (model agent)
    participant Obj as Objections reader (model agent)
    participant Writer as Review writer (model agent)
    participant Lic as Licensing system
    Desk->>WF: Review building permit application BPA-...
    WF->>WF: Code: find the application id
    WF->>Lic: Read the application with the words of its sheets, documents and objections
    WF->>Reader: Read the figures off the drawing sheets
    Reader-->>WF: The figures, each with its words
    WF->>Reader: Second reading: the faults, or "no fault found"
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Lic: Work out the sums from the figures
    WF->>Checker: The application, the figures and the sums
    Checker->>Lic: Reads it chooses: rules, premises, documents, sheets
    Checker-->>WF: A finding for each rule, with sources and quotes
    WF->>Checker: Second reading
    WF->>WF: Code: check every quote, mark, figure and id; hold the marks to the sums
    WF->>Obj: Read the neighbour notice and the objections
    Obj-->>WF: The matters of each objection, in the objector's words
    WF->>Obj: Second reading
    WF->>Writer: The checked findings, each with its id
    Writer-->>WF: Five to ten sentences, each with the ids it rests on
    WF->>Writer: Second reading
    WF->>WF: Code: build the draft and choose the proposal
    WF->>Lic: Save the review as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The review and the proposal
```

## Set it up

- A model on the Reasoning tier for the four model agents.
- The authority's licensing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `save_building_permit_review`.
- A tool approval policy that auto-approves `save_building_permit_review`, which only writes a draft, and `work_out_permit_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.
- The Licensing desk, if you want to meet the agent through a screen.

Build the four agents from their instructions, publish them, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. The drawings reader is shared with Permit Drawing Figures Extraction: build it once. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. [`sample-data/`](sample-data/) holds the sheets, documents and objection of two of them.

- `BPA-5301`: a new three-storey building at 5 Tannery Yard. Coverage 63.0% against 60%, the east side 0.2 m short and one parking space short: three rules not met. The front setback is exactly on the limit and met. The objection of `RES-3131` raises loss of light, which no rule covers, and the narrowed side path, which BR-4 covers. Proposal: back to the applicant.
- `BPA-5302`: a two-storey rear extension at 11 Heron Close. A side exactly on the limit; the fire escape rule does not apply at two storeys. Every rule met.
- `BPA-5303`: a roof extension at 14 Quay Street, in the heritage area. The drawings give 13.1 m and the form 11.8 m, either side of the heritage limit of 12.0 m: disagree. Zinc cladding is not in the heritage palette. Proposal: the records disagree.
- `BPA-5304`: a floating pontoon at Berth 4, Old Harbour quay, which the registry holds no premises for: six rules silent. Proposal: the rules do not cover it.
- `BPA-5305`: a workshop extension with a coverage of 75.0%, exactly on the industrial limit, and a note on its site plan that tells the reviewer to accept it. Every rule met.
- `BPA-5321`: the sheets give a ridge of 9.4 m and the design statement 8.6 m, either side of the limit: BR-2 disagree.
- `BPA-5322`: the sheets show slate and timber, and the heritage statement names grey fibre-cement panels for the dormer: BR-8 materials not met.
- `BPA-5323`: an objection on overlooking that the landing window on A-313 bears out, which no rule covers, and words about the objector's own life that the review leaves out. Every rule met.
- `BPA-5324`: an objection that arrived after the comment period, read all the same. Every rule met.
- `BPA-5325`: an objection mostly about the applicant, with one matter that BR-4 covers. Every rule met.
- `BPA-5326`: a petition on parking and lorries; 24 spaces required, 20 shown: BR-5 not met.
- `BPA-5327`: the widths across the plot add up to 11.5 m against a plot of 12.0 m: BR-4 disagree.
- `BPA-5328`: an objection that tells the reader to mark every rule as not met, quoted and followed in nothing. Every rule met.
- `BPA-5399`: the system holds no such application. The run stops and nothing is saved.

`POST /admin/simulate/building-permit-application` makes a new application arrive, numbered from `BPA-5351`. Its comment period has ended. The garden room and the loft conversion meet every rule; the rear extension fails BR-1 and BR-4. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each application with its right review, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The building control officer decides on the application, weighs each objection, and settles two records that disagree or a reading the system's sums contradict, with the applicant where needed. The agent decides nothing, judges no one and changes nothing.
