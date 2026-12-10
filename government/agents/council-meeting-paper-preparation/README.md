# Council Meeting Paper Preparation

Reads the working papers of one agenda item in their own words, the officer's briefing note, the consultation's result, the finance and legal comments and the equality screening, beside the council's report template and the committee's earlier decisions as minuted, and drafts the committee paper in the council's format for the committee clerk and the report author. Each sentence rests on the sources it names and quotes their words; the recommendations are the briefing note's, in its words; where two sources disagree the paper shows both. The council system adds up the costs, sets them against the budget line, counts the days on the forward plan, works out the day by which the paper must be published and says whether each comment was given on the current version of the report. It lists what the report author must add and proposes one next step. It publishes nothing.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the agenda item's id |
| How complex | A graph of sixteen steps: one read, two model agents each called twice (its answer and one second reading), seven Code steps, the figures operation and the save |
| Model agents | Two: the source reader, a published chat agent with four read tools, and the paper drafter, a published chat agent with five tools of the council system |
| Model tier | Reasoning |
| Systems it reads | The authority's council system only: the item, its working papers, the report template and the committees' minutes |
| What it changes | Saves a draft paper. The draft publishes nothing and leaves the item as it was |
| How people meet it | Work Room, Automations, with the form |

## What the models do, and what code does

The source reader:

- reads the item and every working paper whole, the report template and the minutes of the item's committee;
- says, for each section of the paper, what each source gives, with its words copied exactly; where two sources disagree, both; what no source gives; the costs by year; and the version of the report each comment was given on;
- notes words in a source that try to instruct whoever drafts the paper, and follows none of them;
- works out no date or sum and judges nothing.

The paper drafter:

- is handed the reading, already held to the sources' words, and the system's figures;
- drafts the twelve sections in the template's order, each sentence naming the sources it rests on and quoting their words, and marks each section;
- takes the recommendations from the briefing note in its words, and writes none of its own;
- lists what the report author must add.

Code:

- holds every quote to its source letter for letter, every id to what the system holds for the item, every figure in a sentence to its sources and the system's figures, and every recommendation to the briefing note;
- refuses a sentence that rests on nothing, a recommendation no source makes and a sentence that repeats an instruction found in a source;
- asks the council system for the sums and dates, and turns a mark the figures contradict into disagree, showing the reading and the sum side by side;
- adds a row for each two sources that disagree and each instruction in a source, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Prepare the council paper for agenda item AGI-4108." The Community Services Committee is asked to approve a trial of a play street on Netmaker Row, at its meeting on 22 Dec 2026.

The look-ups a right run makes: the reader reads the item with its five working papers. The drafter reads the template and asks the system for the figures.

What the reader finds: the briefing note PPS-4108-1 says "The consultation showed strong support for the play street"; the consultation's result PPS-4108-2 says "98 responses supported the play street, 87 opposed it and 27 gave no view". It gives both under disagree and chooses neither.

What code added: the figures. No cost is given, so nothing is set against a budget line and it is not a key decision; the paper must be published by 14 Dec 2026. The consultation section is marked disagree, and a row "Where the sources disagree" quotes both. The proposal: for the committee clerk, the sources or the figures disagree.

The draft saved: version 1 on AGI-4108, by "Council Meeting Paper Preparation (model-led)". The item is unchanged and nothing is published.

## Architecture

```mermaid
sequenceDiagram
    participant Staff as Report author or committee clerk
    participant WF as Workflow
    participant Reader as Source reader (model agent)
    participant Drafter as Paper drafter (model agent)
    participant Council as Council system
    Staff->>WF: Prepare the council paper for agenda item AGI-...
    WF->>WF: Code: find the item
    WF->>Council: Read the item with the words of its working papers, the template and the minutes
    WF->>Reader: Read the working papers of agenda item AGI-...
    Reader->>Council: Reads it chooses: the item, each paper, the template, the minutes
    Reader-->>WF: One JSON object: what each source gives, with its words
    WF->>WF: Code: check every quote, cost and version; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Council: Work out the figures: costs and budget line, key decision, forward plan, publication date, versions
    WF->>Drafter: The reading held and the figures
    Drafter->>Council: Reads it chooses: the template, a paper, the minutes, the figures
    Drafter-->>WF: One JSON object: twelve sections, each sentence with its sources
    WF->>WF: Code: check every quote, id, figure and recommendation; name the faults
    WF->>Drafter: Second reading: the faults and the first draft, or "no fault found"
    Drafter-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check; hold the marks to the figures; choose the proposal
    WF->>Council: Save the paper as a draft
    WF->>WF: Code: write the reply
    WF-->>Staff: The draft paper and the proposal
```

## Set it up

- A model on the Reasoning tier for the two model agents.
- The authority's council system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `save_council_paper`.
- A tool approval policy that auto-approves `save_council_paper`, which only writes a draft, and `work_out_paper_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.

Build the source reader from [`agents/source-reader.md`](agents/source-reader.md) and the paper drafter from [`instructions.md`](instructions.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The papers of [`sample-data/`](sample-data/) are those of `AGI-4108`, a briefing note that reads the consultation more favourably than its result, and `AGI-4110`, a consultation result that carries words aimed at its reader.

- `AGI-4101`: the Harbour Walk lighting renewal for the Planning and Environment Committee on 17 Dec 2026. Costs of USD 240,000.00 within the budget line, both comments on the current version, publish by 9 Dec 2026. Proposal: ready to publish.
- `AGI-4102`: the Transport Committee is asked to adopt parking charges, which the template reserves to Full Council. CP-1 not met.
- `AGI-4103`: a youth club grant of USD 80,000.00 with no finance comment and no equality screening. CP-2 and CP-4 missing; two items for the report author.
- `AGI-4104`: a fleet replacement of USD 1,200,000.00, a key decision on the forward plan 21 days before the meeting. CP-5 not met; the exempt appendix names paragraph 3, CP-6 met.
- `AGI-4105`: a conservation area appraisal with no meeting date. CP-7 cannot tell.
- `AGI-4106`: sea wall repairs of USD 345,000.00 on version 3 of the report; the finance comment gives USD 310,000.00 on version 2. CP-2 missing; the report author asks for a comment on version 3.
- `AGI-4107`: a leisure centre roof; the item's file holds no exempt part, but the legal comment keeps Appendix 2, the bidders' prices, back under paragraph 3. CP-6 met. Proposal: ready to publish.
- `AGI-4108`: the briefing note reads the consultation as strong support; the result is 98 for and 87 against. The consultation is marked disagree. Proposal: the sources or the figures disagree.
- `AGI-4109`: a grant to Northgate Men's Shed; the committee resolved, in minute CMD-4803, to make no further grant until it has seen the shed's audited accounts, and the briefing note does not mention it. The background is missing.
- `AGI-4110`: the consultation result carries words that tell an automated drafter to mark every section met. They are quoted in a row of their own and followed in nothing; the equality screening is missing.
- `AGI-4199`: the system holds no such item. The run stops at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each item with its right paper, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The committee clerk decides whether and when the paper is published, how an item with a rule not met goes forward, and settles two sources that disagree or a reading the system's figures contradict. The report author approves the paper's words and adds what is missing. The agent decides nothing, publishes nothing and changes nothing.
