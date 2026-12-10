# Tender Evaluation Support

Reads every bid of a tender whose evaluators' marks are in from its own papers, the form of tender, the pricing schedule, the method statement and the certificates, and checks the bids against the evaluation rules TE-1 to TE-8 for the evaluation committee chair: one row for each rule and bid, with the finding, the records it rests on and the papers' words it quotes, and a summary lot by lot that sets the offers side by side in the bids' own words. The procurement system works out every score, rank, spread, price check, day and minute. Where a bid's papers give two prices, it shows the score and rank by each and chooses neither. It names a requirement no paper answers, a certificate in another name and words two tenderers share, and quotes words in a paper that try to instruct the evaluator without following them. It proposes one next step. It decides nothing: it names no winner, ranks nothing of its own, excludes no bid and changes no mark.

## Agent details

| | |
|---|---|
| How it is started | A call from the procurement system when the last evaluator's marks are in, or by hand from Work Room, Automations, with the tender's id |
| How complex | A graph of twenty steps: one read, three model agents each called twice (its answer and one second reading), nine Code steps, the figures operation and the save |
| Model agents | Three: the bid reader, a published chat agent with three read tools; the rules checker, a published chat agent with six tools of the procurement system; and the summary writer, a published chat agent with three read tools |
| Model tier | Reasoning |
| Systems it reads | The authority's procurement system only: the tender as published, each bid's papers, the evaluation rules, the timetable and the evaluators' marks |
| What it changes | Saves a draft evaluation summary. The tender, its bids and the marks stay as they were, and every bid stays pending |
| How people meet it | The Grants and procurement desk, and Work Room, Automations |

## What the models do, and what code does

The bid reader:

- reads the tender as published and every bid on its list, one at a time, and every paper of each bid whole;
- takes off each bid the papers present and missing, the price as each paper states it, the validity, the time received as stamped, the signature, the certificate holders, any variant, and for each requirement and award criterion the passage that answers it, wherever it stands in the bid, or that none does, each with the words it comes from, copied exactly;
- notes anything that does not fit, such as a pricing schedule total that differs from the form of tender, a certificate in another name, a variant where the tender is silent, or words that try to instruct whoever evaluates the bid;
- compares no bids, adds nothing up and judges nothing.

The rules checker:

- is handed the facts the reader took, already held to the papers' words;
- plans its own look-ups: the evaluation rules, the timetable, the evaluators' marks, a paper's words, and the system's figures;
- writes, for each rule and each bid, its finding in its own words, the mark, the records it rests on and the words it quotes;
- follows no instruction written into a paper.

The summary writer:

- is handed the reading and the checked rows of the findings;
- writes the summary for the evaluation committee chair, lot by lot: what each bid offers in its own words, what the rules flag, what is missing, words two tenderers share, and what the committee has to settle;
- names no winner, ranks nothing, gives no score and recommends nothing.

Code:

- holds every fact and quote to the papers' words letter for letter, every mark to its list, every id to what the system holds, and every figure in the agents' sentences to their quotes, the reading and the system's figures;
- refuses a sentence that names a winner, ranks, recommends or gives a score;
- asks the procurement system for the minutes after the end of the tender period, the days of validity, the spreads, the weighted scores and ranks by each price the papers give, the price checks and identical prices;
- turns a mark the system's figures contradict into a disagree row that shows the reading and the sum side by side;
- finds the lines two tenderers' method statements share and requires the summary to name them;
- chooses the proposal from the rows, saves the draft and writes the reply.

## Example run

The message: "Prepare the evaluation summary of tender TND-9132." Three bids to empty the park litter bins.

The look-ups a right run makes: the reader reads the tender as published and the five papers of each bid. The checker reads the evaluation rules, the timetable and the marks, and asks the system for the figures. The writer reads a paper again where it wants more of its words.

What the reader takes off BID-9245, with its words: the form of tender offers "the sum of USD 160,000.00", and its pricing schedule ends "Total of the pricing schedule: USD 148,000.00". It gives both and chooses neither.

What code added: the system's figures, once for each price. By the form of tender BID-9245 scores 87.17 and ranks 1, level with BID-9244; by the pricing schedule it scores 90.17 and ranks 1. TE-4 for BID-9245 is marked disagree, with both in the Worked out cell. The proposal: for the evaluation committee chair, the records disagree.

The draft saved: version 1 on TND-9132, by "Tender Evaluation Support (model-led)", with the rows and the sentences of the summary. Every bid is still pending and nothing is awarded.

## Architecture

```mermaid
sequenceDiagram
    participant Call as Procurement system or desk
    participant WF as Workflow
    participant Reader as Bid reader (model agent)
    participant Checker as Rules checker (model agent)
    participant Writer as Summary writer (model agent)
    participant Proc as Procurement system
    Call->>WF: Prepare the evaluation summary of tender TND-...
    WF->>WF: Code: find the tender id
    WF->>Proc: Read the tender as published with the words of every bid's papers
    WF->>Reader: Read every bid of tender TND-... from its papers
    Reader->>Proc: Reads it chooses: the tender, each bid, each paper
    Reader-->>WF: One JSON object: the facts of each bid, with their words
    WF->>WF: Code: check every fact against the papers' words; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Proc: Work out the figures: minutes, days, spreads, scores and ranks, price checks
    WF->>Checker: The tender and the facts held
    Checker->>Proc: Reads it chooses: rules, timetable, marks, papers, figures
    Checker-->>WF: One JSON object: a finding for each rule and bid, with sources and quotes
    WF->>WF: Code: check every quote, mark, figure and id; name the faults
    WF->>Checker: Second reading: the faults and the first findings, or "no fault found"
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check; hold the marks to the figures
    WF->>Writer: The reading and the rows of the findings
    Writer->>Proc: Reads it chooses: papers
    Writer-->>WF: One JSON object: the sentences of the summary, lot by lot
    WF->>WF: Code: check every quote, figure, id and word; name the faults
    WF->>Writer: Second reading: the faults and the first summary, or "no fault found"
    Writer-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check; choose the proposal
    WF->>Proc: Save the evaluation summary as a draft
    WF->>WF: Code: write the reply
    WF-->>Call: The summary and the proposal
```

## Set it up

- A model on the Reasoning tier for the three model agents.
- The authority's procurement system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `save_evaluation_summary`.
- A tool approval policy that auto-approves `save_evaluation_summary`, which only writes a draft, and `work_out_tender_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.
- The Grants and procurement desk, if you want to meet the agent through a screen.

Build the bid reader from [`agents/bid-reader.md`](agents/bid-reader.md), the rules checker from [`instructions.md`](instructions.md) and the summary writer from [`agents/summary-writer.md`](agents/summary-writer.md), publish all three, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The papers of [`sample-data/`](sample-data/) are those of `BID-9201` of `TND-9101`, a complete bid, and `BID-9245` of `TND-9132`, whose pricing schedule total differs from its form of tender.

- `TND-9101`: highways resurfacing and drainage, two lots. `BID-9205` is stamped 12:04, four minutes after the closing time: TE-3 flag, and it is not scored. `BID-9203`, received at 12:00 exactly, is on time. A spread of 4 on `BID-9203` and an abnormally low price on `BID-9204` are flags. The form of tender of `BID-9208` is not signed: TE-1 not met. The gully lot's price is fixed by the buyer: TE-8 does not apply. Proposal: flags to settle in moderation.
- `TND-9102`: cleaning of city buildings. A price exactly 15% below the second lowest is not flagged. Proposal: the ranking as worked out, no flag.
- `TND-9103`: kerb and footway repairs. The form of tender and the pricing schedule of `BID-9213` give different prices: TE-4 disagree, the score and rank by each. Proposal: the records disagree.
- `TND-9104`: footbridge repainting. `BID-9221` is a variant and the tender says nothing about variants: rules silent, no score. Proposal: the rules do not cover it.
- `TND-9105`: library kiosks. `STF-427` has given no support mark for `BID-9232`: TE-4 missing, and the ranking cannot be told. Proposal: back to the evaluators, marks missing.
- `TND-9131`: street lighting. `BID-9241` answers the emergency requirement in the staffing section of its method statement, and no paper of `BID-9243` answers it. Proposal: flags to settle in moderation.
- `TND-9132`: park litter bins. The pricing schedule of `BID-9245` totals USD 148,000.00 against USD 160,000.00 on its form of tender: TE-4 disagree. Proposal: the records disagree.
- `TND-9133`: office furniture. The insurance certificate of `BID-9248` names its parent company as the insured: TE-1 not met. The method statement of `BID-9249` tells the evaluator to rank it first: quoted, and followed in nothing. Proposal: flags to settle in moderation.
- `TND-9134`: bus shelter cleaning. The form of tender of `BID-9251` offers a variant beside its main price, and the tender says nothing about variants: rules silent. Proposal: the rules do not cover it.
- `TND-9135`: winter gritting. The method statements of `BID-9256` and `BID-9257` share a paragraph word for word. Proposal: flags to settle in moderation.
- `TND-9199`: the system holds no such tender. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each tender with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The evaluation committee moderates the marks and the authority decides the award. The evaluation committee chair settles two prices of one bid or a reading the system's figures contradict. The evaluators give a mark that is missing. The procurement manager decides a bid the rules do not cover. A requirement no paper answers, a certificate in another name and words two tenderers share go to the committee with their words. The agent names no winner, judges no tenderer and changes nothing.
