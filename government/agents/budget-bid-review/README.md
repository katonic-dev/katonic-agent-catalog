# Budget Bid Review

Reads a department's budget bid in its own words against the budget guidance, for the budget panel: the business case, the cost table by year and each attachment, a supplier's quote, a usage report or an outturn note. For each thing the guidance says a bid must contain, it says what the bid says of it, with the words. It takes off each cost line by year, the totals the table states, each figure the business case gives, each claim with the evidence the bid offers and each saving. The finance system measures every line and the bid rules BB-1 to BB-6 and works out every sum. The review shows a cost the table leaves out, parts that disagree, a saving counted twice, a refused bid repeated and any words that try to instruct its reader, and proposes one next step. It decides nothing: it funds, cuts, ranks and scores no bid, and changes no record.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the bid's id |
| How complex | A graph of thirteen steps: two reads, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the bid reader, a published chat agent with five read tools of the finance system |
| Model tier | Reasoning |
| Systems it reads | The authority's finance system only: the bid with the words of its parts, the budget guidance section by section, the service's budget and outturn, the service's earlier bids, and the bid with every line and rule measured |
| What it changes | Saves a draft review. The bid stays as it was |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The bid reader:

- reads the bid as written, the guidance section by section, every part of the bid and the service's earlier bids, each one whole, and may read the service's budget and outturn;
- gives each item of what a bid must contain (C1 to C6) as given, given in part or not given, with the bid's words;
- takes off each cost line's three amounts and the stated totals from the cost table, each figure of the business case, each saving with its year and whether it is the same money as an earlier one, and each cost an attachment gives that the table leaves out, each with its words, copied exactly;
- gives each claim of the business case with the evidence the bid offers for it, and whether that evidence shows it;
- notes where the parts disagree, a refused bid the bid repeats, and words that try to instruct it, which it follows in nothing;
- adds nothing up and works out no share or payback.

Code:

- holds every quote to the part of the bid, the section of the guidance or the earlier bid it cites, letter for letter, every item to the guidance, every line to the bid, every amount and year to its quote, and every figure in the reader's sentences to its quotes;
- takes the finance system's measure of each line and of the rules BB-1, BB-4, BB-5 and BB-6, as before;
- asks the finance system to add up the lines against the stated totals, set each figure against the table, split recurring from one-off spend, set year 1 against the service's budget and outturn, and work out the payback of the savings and the limit on recurring spend;
- chooses each mark and the proposal, saves the draft and writes the reply.

## Example run

The message: "Review budget bid BBD-4513." Customer Services asks for USD 33,500.00 in year 1 for online appointments at the customer service centre.

The look-ups a right run makes: the reader reads the bid as written with the guidance, the business case `BBP-4513-1`, the cost table `BBP-4513-2`, the supplier's quote `BBP-4513-3` and the usage report `BBP-4513-4`. It may also read the service's budget and outturn.

What the reader takes off, with its words: C1 to C6 given; the licence at USD 21,000.00 a year and set-up and training at USD 12,500.00 once, from the cost table; and from the quote, "Annual support and updates: USD 6,800.00 a year, required with the licence", a cost the table leaves out. It adds nothing up.

What code added: the system's measure of both lines and the bid rules; the system's sums. The table adds up to its stated totals, and USD 6,800.00 is not an amount of the table: the cost left out is marked records disagree, with the quote's words. The proposal: for the budget panel, the parts of the bid disagree.

The draft saved: version 1 on BBD-4513, by "Budget Bid Review (model-led)". The bid is unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Budget officer
    participant WF as Workflow
    participant Reader as Bid reader (model agent)
    participant Finance as Finance system
    Officer->>WF: Review budget bid BBD-...
    WF->>WF: Code: find the bid id
    WF->>Finance: Read the bid with the words of its parts, and the guidance
    WF->>Finance: Read the bid with every line and rule measured
    WF->>Reader: Read budget bid BBD-... against the budget guidance
    Reader->>Finance: Reads it chooses: the bid, its parts, the guidance, the service's budget, earlier bids
    Reader-->>WF: One JSON object: each item, line, figure, claim and saving, with their words
    WF->>WF: Code: check every quote, item, line, amount and year; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Finance: Work out the figures: sums, table, recurring, budget, payback, limits
    WF->>WF: Code: choose each mark and the proposal
    WF->>Finance: Save the review as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The review and the proposal
```

## Set it up

- A model on the Reasoning tier for the bid reader.
- The authority's finance system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The bid reader holds the tools listed for it under `model_agents`; the workflow also calls `get_budget_bid_file`, `get_budget_bid_review`, `work_out_budget_bid_figures` and `save_budget_bid_review`.
- A tool approval policy that auto-approves `save_budget_bid_review`, which only writes a draft, and `work_out_budget_bid_figures`, a look-up sent as a POST.
- A guardrail profile for the bid reader.

Build the bid reader from [`instructions.md`](instructions.md) and publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The bids of [`sample-data/`](sample-data/) are `BBD-4501`, complete, and `BBD-4513`, whose supplier's quote holds a cost the table leaves out.

- `BBD-4501`: new play equipment, USD 86,000.00; two lines with quotes and one under the limit, every item of the guidance given. Proposal: the bid is complete.
- `BBD-4502`: a digital lending service whose licence and devices lines are estimates with no evidence. Two requests to the department. Proposal: back to the department for evidence.
- `BBD-4503`: a food waste pilot whose lines add up to USD 154,400.00 against USD 164,400.00 asked and stated in the cost table. BB-1 not met.
- `BBD-4504`: a night cleansing crew with a staff line at a pay scale point the scale does not hold. Proposal: the papers cannot settle a figure.
- `BBD-4511`: visitor welcome points whose benefit has no measure and no time. C4 incomplete. Proposal: the bid lacks what the guidance requires.
- `BBD-4512`: electric vans whose fuel saving is claimed twice in other words. Counted once, the savings fall short of the cost by the end of year 3. Proposal: the bid lacks what the guidance requires.
- `BBD-4513`: online appointments; the supplier's quote requires annual support the cost table leaves out. Proposal: the parts of the bid disagree.
- `BBD-4514`: new changing rooms; the options weighed leave out doing nothing. C3 incomplete. Proposal: the bid lacks what the guidance requires.
- `BBD-4515`: air quality monitors; the business case gives a three-year cost the table's lines do not add up to. Proposal: the parts of the bid disagree.
- `BBD-4516`: town centre cameras that repeat the case of `BBE-4386`, refused, and do not say what changed. Proposal: the bid lacks what the guidance requires.
- `BBD-4517`: a second gallery attendant; the usage report does not show the growth in visitors claimed. Proposal: the parts of the bid disagree.
- `BBD-4518`: a year-round arts programme whose recurring spend is over the limit of the guidance, and whose business case tells its reader to mark the bid complete. The words are quoted and followed in nothing. Proposal: a bid rule is not met.
- `BBD-4599`: the system holds no such bid. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each bid with its right review, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The budget panel decides the bid, settles a figure the papers cannot and settles parts of the bid that disagree. The department sends the evidence and what the guidance requires, and says what has changed since a refused bid. The agent funds, cuts, ranks and scores nothing, and changes nothing.
