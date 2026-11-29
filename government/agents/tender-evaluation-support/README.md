# Tender Evaluation Support

For a tender whose evaluators' marks are in, sets out lot by lot each bid's weighted score and rank as the authority's procurement system worked them out, and each finding against the evaluation rules TE-1 to TE-8, so that the evaluation committee chair comes to moderation with the whole picture: documents missing, bid validity, a late bid, a spread of marks of more than 3, an abnormally low price, identical prices and a price the buyer fixed. It shows a bid whose form of tender and pricing schedule give different prices both ways and chooses neither. It names no winner and excludes no bid.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the procurement system when the last evaluator's marks are in, or a person starting it by hand |
| How people meet it | A tender evaluation: the Grants and procurement desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's procurement system: the tender with its lots and award criteria, each bid with its documents, validity, time of receipt and the evaluators' marks, and the system's scores, ranks and findings, in one read |
| Changes | Saves a draft evaluation summary. The draft awards nothing, excludes no bid and leaves every bid pending |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the tender, every time. One read gives the tender as published (its lots, award criteria and weights, the documents every bid must hold, the minimum validity, whether variants are allowed) and each bid as received, and what the system worked out: for each lot the evaluators by name, each bid's measures, the weighted scores and ranks from exact figures, the ranking sentence and the findings, each with a standing and a sentence.
- Writes one row for each finding of each lot, lot by lot: each bid's weighted score and rank, marked worked out, and each check with the system's sentence and its standing as the mark: met, not met, flag, does not apply, missing, disagree or rules silent. It judges no finding again and works out no figure.
- Marks a bid received at the closing time exactly, a spread of exactly 3, a valid-until date on the 90th day and a price exactly 15% below the second lowest as met, with the system's sentence that says so. On a lot whose price the buyer fixed, the price checks do not apply.
- Where a bid's form of tender and pricing schedule give different prices, shows the score and rank by each and chooses neither.
- Where a variant bid comes in and the tender neither allows nor forbids variants, marks it rules silent and gives it no score or rank.
- Where an evaluator's mark is missing, says the lot's ranking cannot be told, and gives the other bids' scores only as worked out so far.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the ranking as worked out, no flag; flags to settle in moderation; back to the evaluators, marks missing; the records disagree; or the rules do not cover it.

## What it does not do

- Name a winner, recommend a bid, award a contract, or exclude or disqualify a bid.
- Change or moderate a mark, or write to a tenderer.
- Work out a mean, a score, a rank, a percentage or a spread of its own, or score a bid the system did not score.
- Choose between a bid's form of tender and its pricing schedule where they disagree.
- Check interest declarations: that is Supplier Due Diligence's work.
- Guarantee the same words on every run. The summary is a draft for the evaluation committee chair. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The evaluation's read already gives every bid with its marks and the system's scores and findings, so the agent reads neither the evaluation rules nor a bid apart.
- The Grants and procurement desk, which sends the tender's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_evaluation_summary` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft evaluation summary. For the evaluation committee chair. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each finding of each lot, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Tender Evaluation Support (automation)".
- **The form.** One field, "Tender": the tender's id.
- **What a run does.** One work step hands the agent the message "Prepare the evaluation summary of tender" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call from the procurement system when the last evaluator's marks for a tender are in, with the tender's id. On the invented authority, `POST /admin/simulate/evaluation-marks-in` makes that call for the demo, naming `TND-9101` to `TND-9105` in turn. It keeps the call as a record of its own and adds or changes no tender, bid or mark.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one start by the call.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `TND-9101`: highways resurfacing and drainage, two lots. A bid 4 minutes late is not scored; a bid at the closing time exactly is on time. `BID-9204` ranks first on the carriageway lot at 71.33 and is 21.31% below the mean: abnormally low. A spread of 4 is flagged; a spread of exactly 3 is not. On the gully cleaning lot the buyer fixed the price, so three bids at USD 96,000.00 are not identical prices; one form of tender is not signed. Proposal: flags to settle in moderation.
- `TND-9102`: cleaning of city buildings. `BID-9210` is exactly 15.00% below the second lowest, which is not flagged. Proposal: the ranking as worked out, no flag.
- `TND-9103`: kerb and footway repairs. `BID-9213`'s form of tender says USD 286,400.00 and its pricing schedule USD 268,400.00: rank 3 by one, rank 1 by the other. Proposal: the records disagree.
- `TND-9104`: footbridge repainting, with a variant bid where the tender is silent: rules silent, not scored. Proposal: the rules do not cover it, for the procurement manager.
- `TND-9105`: library kiosks, with one evaluator's mark missing. The lot's ranking cannot be told. Proposal: back to the evaluators.
- `TND-9199`: the system holds no such tender. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The evaluation committee moderates the marks and settles a disagreement between a bid's two price records, and the authority decides the award. The evaluators complete a missing mark. Where the rules do not cover a bid, the procurement manager decides how it is dealt with. The agent decides nothing, judges no one and changes nothing.
