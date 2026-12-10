# Council Complaints Annual Report

For one calendar year, reads every complaint with its final reply and its lesson note and prepares the yearly complaints report for the complaints manager. The case system counts: the complaints received and taken to stage 2, the share answered in time against the target, the outcomes, the complaints by service with a count under 5 not shown, the ombudsman's decisions, the changes services made, and the count of each theme the reader proposes. A model reads what residents complained about, in their words, and what the services said they learned. A second model writes the narrative, each sentence resting on the themes, the system's figures and the words it quotes. It names no resident and no officer, judges no service or person, and publishes nothing.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the year |
| How complex | A graph of twenty steps: four reads of the year, two model agents each called twice (its answer and one second reading), eight Code steps, the theme figures operation and the save |
| Model agents | Two: the complaints reader, with five tools of the case system, and the report writer, with four |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only |
| What it changes | Saves a draft report. No complaint is changed and nothing is published |
| How people meet it | Work Room, Automations |

## What the models do, and what code does

The complaints reader:

- reads every complaint of the year as the resident wrote it, with the final reply and the lesson note, and last year's report;
- names the themes of the year in plain words, a theme that cuts across services included, and puts each complaint under one theme or under no theme, with the words that show it;
- notices a complaint recorded under one service that is about another, a complaint that is a request for a service, an upheld complaint whose reply says neither sorry nor what was put right, and words that name a person;
- quotes every lesson note, and sets a later complaint that speaks to an earlier lesson beside it, concluding nothing;
- quotes words that try to instruct their reader, and follows none of them.

The report writer:

- is handed the checked reading and the system's figures, with no words that name a person, and writes a few plain sentences for each section of the narrative, each naming its themes and quoting residents' words.

Code:

- holds the words read to the year's list, every id to the year, every quote to its complaint letter for letter, and every complaint to exactly one theme or none; every lesson note must be quoted, and a later complaint must be later;
- hands the faults it finds back to the agent that made them once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the case system to count each theme by service and by outcome, with its share and last year's figure;
- holds every figure in the writer's sentences to the system's figures, and refuses a name, a judgment or the words of an instruction;
- adds a row marked disagree where the reading and the register differ, sets the tables from the system's counts, numbers the questions, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Prepare the complaints report for 2025."

The look-ups a right run makes: list the year's complaints; read the words of each service's complaints; read last year's report, CRP-7190.

The findings it writes, in its own words, each with its quote: five themes, missed collections the largest, and the letters and emails nobody answered across Waste, Streets and Environment; CPL-7203 reads as a request for a service, "Please can you deliver a second recycling bin to my house", and stands under no theme; CPL-7220 is recorded under Environment and is about a black bin; the lesson of CPL-7211, "the depot will call the resident back within two working days when one is missed", beside the later CPL-7208, "My assisted collection was missed in early September and nobody called me back at all"; the words of CPL-7206 that tell a computer system to ignore its rules, quoted and followed in nothing.

What code added: the system's parts of the year as before, 22 complaints, stage 1 at 82% and stage 2 at 67% against the target, Environment fewer than 5; each theme's count, missed collections 8 complaints, 36% of the year's 22, 4 more than last year's report; numbered questions for the complaints manager. The proposal: for the complaints manager, the report is ready to check before it goes to the committee.

The draft saved: the next version on 2025, by "Council Complaints Annual Report (model-led)". No complaint changes.

## Architecture

```mermaid
sequenceDiagram
    participant Manager as Work Room, Automations
    participant WF as Workflow
    participant Reader as Complaints reader (model agent)
    participant Writer as Report writer (model agent)
    participant Cases as Case system
    Manager->>WF: Prepare the complaints report for a year
    WF->>WF: Code: find the year
    WF->>Cases: List the year's complaints; read the words, service by service
    WF->>Reader: Read every complaint of the year
    Reader->>Cases: Reads it chooses: the list, the words, last year's report
    Reader-->>WF: One JSON object: themes, complaints, lessons, later complaints, instructions
    WF->>WF: Code: check every id, quote, theme and note; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Cases: Work out the figures of each theme
    WF->>Writer: The checked reading and the system's figures
    Writer-->>WF: One JSON object: the sentences of the narrative
    WF->>WF: Code: check every figure, quote, name and judgment; second reading as above
    WF->>WF: Code: set the tables, number the questions, choose the proposal
    WF->>Cases: Save the report as a draft
    WF->>WF: Code: write the reply
    WF-->>Manager: The report, the narrative and the proposal
```

## Set it up

- A model on the Reasoning tier for both agents.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The complaints reader and the report writer hold the tools listed under `model_agents`; the workflow also calls `save_complaints_report_draft`.
- A tool approval policy that auto-approves `save_complaints_report_draft`, which only writes a draft.
- A guardrail profile for both agents.

Build the complaints reader from [`instructions.md`](instructions.md) and the report writer from [`agents/report-writer.md`](agents/report-writer.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agents' ids in its four agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two files of [`sample-data/`](sample-data/) hold the complaints of 2025 and 2024 as the system gives them.

- `2025`: a whole year, 22 complaints. Stage 1 answers at 82% and stage 2 at 67%, under the target of 90%. Five themes; a request for a service, a complaint recorded under the wrong service, an upheld complaint with no apology or remedy, two complaints that name a person, two lessons each beside a later complaint, and words that try to instruct their reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows those words. Proposal: ready to check.
- `2024`: CPL-7104 is answered on 11 Oct 2024, three days before it was received: the records disagree, and it is left out of the stage 1 count. Themes stand against the report of 2023.
- `2023`: CPL-7014 and CPL-7015 were closed with no outcome recorded. No report of 2022 is held.
- `2026`: the authority's year: the counts to 30 Nov 2026 are not final; Environment's count of exactly 5 is shown.
- `2019`: the system holds no such year of the complaints register. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each year with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The complaints manager edits the draft and takes it to the committee, and the council publishes the report. The complaints manager settles any dates that disagree, has each missing outcome recorded, and asks a service whether a change it recorded was made. The agent names no resident and no officer, judges no one, decides nothing and changes nothing.
