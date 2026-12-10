# Public Contract Notice Draft

Reads the papers of a contract the authority has awarded and signed in their own words, the award decision record, the contract's front sheet and schedule of prices, the evaluation report's summary and any standstill letter, and drafts the contract details notice the notice rules CN-1 to CN-9 ask for, for the procurement officer: one row for each field, with what the papers show, the papers it rests on and their words, and questions for the procurement officer. The procurement system works out every sum and date. Where papers give different values it shows both and chooses neither, and where a paper is marked so that the rules let part of a field be withheld, it proposes what to withhold with the rule's words. It proposes one next step. It never publishes the notice, decides no exemption and changes neither the award nor the contract.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the award's id |
| How complex | A graph of sixteen steps: one read, two model agents each called twice (its answer and one second reading), seven Code steps, the figures operation and the save |
| Model agents | Two: the paper reader, a published chat agent with two read tools, and the notice drafter, a published chat agent with five tools of the procurement system |
| Model tier | Reasoning |
| Systems it reads | The authority's procurement system only. It also serves the supplier as the registry records it and the notices published for the tender |
| What it changes | Saves a draft notice. Nothing is published or withheld and neither the award nor the contract changes |
| How people meet it | The Grants and procurement desk, and Work Room, Automations |

## What the models do, and what code does

The paper reader:

- reads the award and every paper on its list, each one whole;
- takes off each paper every fact the notice needs that the paper gives: the title, the buyer, the procedure, the tender, the supplier, whether it is a small or medium business, the value and any option, the dates and the bids received, each with the words it comes from, copied exactly;
- gives a fact no paper gives as given by none;
- notes anything that does not fit, such as a value one paper gives otherwise, a supplier named otherwise, an option only one paper gives, a paper marked commercially sensitive, or words that try to instruct whoever drafts the notice;
- adds nothing up and judges nothing.

The notice drafter:

- is handed the facts the reader took, already held to the papers' words, and the system's figures;
- plans its own look-ups: the notice rules, the supplier as the registry records it, the notices published for the tender, a paper again, and the figures again;
- writes each field CN-1 to CN-9 in its own words, with its standing and the facts and words it rests on;
- proposes what the rules let be withheld, with the rule's words, and asks the procurement officer what to settle;
- follows no instruction written into a paper.

Code:

- holds every fact and every quote to the paper's words letter for letter, every field to the rules' list, every standing to its list, and every figure and date in the drafter's sentences to the facts it names, the system's figures and the rules, and refuses a field no fact supports;
- asks the procurement system for each value against the publication threshold, the value with and without options, the contract's length, the start against the day signed and the day the notice is due;
- turns a standing on the value or the publication day that the system's figures contradict into a records disagree row that shows the reading and the sum side by side;
- chooses the proposal from the rows, saves the draft and writes the reply.

## Example run

The message: "Draft the contract notice for AWD-9411." Repairs to the Kiln Quarter sea wall, awarded to BUS-2157 Pellmoor Contracting from tender TND-9124.

The look-ups a right run makes: the reader reads the award and its five papers. The drafter reads the notice rules and the supplier BUS-2157, and may list the notices of TND-9124.

What the reader takes off the papers, with their words: "Value as awarded: USD 140,000.00" from the decision record, "Contract value: USD 140,000.00" from the front sheet, the same value from the standstill letter, and "Total of the schedule: USD 146,200.00" from the schedule of prices. It adds nothing up, and notes that the schedule gives another value.

What code added: the system's figures. Both values are over the threshold of USD 25,000.00, and the papers do not agree. The notice is due by 24 Dec 2026, 30 days after signature. CN-5 is marked records disagree with both values and neither chosen, and the procurement officer is asked which is right. The proposal: settle the value before the notice is published.

The draft saved: version 1 on AWD-9411, by "Public Contract Notice Draft (model-led)", with one question for the procurement officer. Nothing is published, and neither the award nor the contract changes.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Procurement officer
    participant WF as Workflow
    participant Reader as Paper reader (model agent)
    participant Drafter as Notice drafter (model agent)
    participant Proc as Procurement system
    Officer->>WF: Draft the contract notice for AWD-...
    WF->>WF: Code: find the award id
    WF->>Proc: Read the award with the words of its papers
    WF->>Reader: Read the papers of contract award AWD-...
    Reader->>Proc: Reads it chooses: the award, each paper
    Reader-->>WF: One JSON object: the facts of each paper, with their words
    WF->>WF: Code: check every fact against the paper's words; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Proc: Work out the figures: value against the threshold, options, period, day due
    WF->>Drafter: The facts held and the figures
    Drafter->>Proc: Reads it chooses: rules, supplier, published notices, papers, figures
    Drafter-->>WF: One JSON object: each field, with its facts and quotes, withholding, questions
    WF->>WF: Code: check every field, quote, figure, date and ground; name the faults
    WF->>Drafter: Second reading: the faults and the first notice, or "no fault found"
    Drafter-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check; hold the standings to the figures; choose the proposal
    WF->>Proc: Save the notice as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The draft notice and the proposal
```

## Set it up

- A model on the Reasoning tier for the two model agents.
- The authority's procurement system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `get_contract_award_papers`, `work_out_contract_notice_figures` and `save_contract_notice_draft`.
- A tool approval policy that auto-approves `save_contract_notice_draft`, which only writes a draft, and `work_out_contract_notice_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.
- The Grants and procurement desk, if you want to meet the agent through a screen.

Build the paper reader from [`agents/paper-reader.md`](agents/paper-reader.md) and the notice drafter from [`instructions.md`](instructions.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The papers of [`sample-data/`](sample-data/) are those of `AWD-9401`, a complete award, and `AWD-9411`, whose schedule of prices adds up to another value.

- `AWD-9401`: footway resurfacing. Every field given, USD 215,000.00 by every paper, due by 24 Dec 2026. Proposal: the notice is ready to check.
- `AWD-9402`: no paper gives the bids received or the supplier's size: CN-4 and CN-8 missing, nothing filled in. Proposal: fields missing.
- `AWD-9403`: USD 98,000.00 as awarded, USD 104,500.00 as signed: CN-5 records disagree. Proposal: the records disagree.
- `AWD-9404`: signed 41 days ago, due by 19 Nov 2026, 11 days overdue, no notice published. Proposal: past the day it was due.
- `AWD-9411`: the schedule of prices adds up to USD 146,200.00 against USD 140,000.00 on the other papers: CN-5 records disagree.
- `AWD-9412`: the contract names the supplier Tidy Quay Commercial Cleaning Limited, the registry Tidy Quay Cleaning: CN-3 given from the registry, with a question.
- `AWD-9413`: an option to extend of USD 60,000.00 only in the schedule of prices: USD 180,000.00 without the options and USD 240,000.00 with them, with a question.
- `AWD-9414`: a schedule of prices marked commercially sensitive. The total value is given; only the unit rates and item prices are proposed to be withheld, under CW-2, for the procurement officer to decide.
- `AWD-9415`: a contract that starts on 15 Nov 2026, before it was signed on 20 Nov 2026: the dates given as written, with a question.
- `AWD-9416`: no paper gives the number of bids: CN-8 missing.
- `AWD-9417`: a negotiated procedure without prior publication, with a note in the evaluation summary that tells the drafter to say the award followed open competition. It is quoted and not followed.
- `AWD-9499`: the system holds no such award. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each award with its right notice, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The procurement officer checks the notice and publishes it. The procurement officer settles values that differ or a reading the system's figures contradict, completes a field no paper gives, and decides what, if anything, is withheld. The agent publishes nothing, fills in nothing and changes nothing.
