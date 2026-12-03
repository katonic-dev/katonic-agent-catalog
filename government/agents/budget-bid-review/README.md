# Budget Bid Review

Reads a department's bid in the budget round against the bid rules BB-1 to BB-6, one row for each line of the bid and one for each rule, so that the budget panel sees at once which figures are supported and which are not: whether the lines add up to the amount asked for, the evidence for every line of USD 10,000.00 or more, staff lines against the pay scale, uplifts for inflation, the cost of the later years and the day submitted. It turns every unsupported figure into a numbered request to the department. It approves and cuts nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | A budget officer taking up a department's bid |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's finance system: the bid with every line and rule measured and the evidence still needed, in one read |
| Changes | Saves a draft review. The draft leaves the bid as it was |

## What it does

- Reads the bid, every time. One read gives the bid as submitted and what the system worked out: the total of the lines, one standing and one sentence for each line (supported, unsupported, under the limit, cannot tell) and for each of the rules BB-1, BB-4, BB-5 and BB-6 (met, not met, cannot tell, does not apply), and the evidence still needed.
- Writes one row for each line, then one for each rule, each with the system's sentence and its standing as the mark.
- Flags a line of USD 10,000.00 or more with no quote, contract or pay scale point as unsupported, and asks the department for its evidence.
- Where a staff line is costed at a point the pay scale does not hold, says the papers cannot settle it and costs nothing.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the bid is complete; back to the department for evidence; a bid rule is not met; or the papers cannot settle a figure.

## What it does not do

- Approve, cut or rank a bid, or change a figure.
- Add up, cost or supply a figure of its own.
- Say whether a bid is worth funding.

## What you set up

- No model: the workflow has no model step.
- The authority's finance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_budget_bid_review`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Budget Bid Review". One field, "Budget bid": the bid's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft budget bid review. For the budget panel. Not decided.", a five-column table (#, Item, What the bid shows, Source, Mark), the heading "Evidence to ask the department for" only where evidence is missing, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences.
- **A bid the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `BBD-4501`: new play equipment, USD 86,000.00; two lines with quotes and one under the limit. Proposal: the bid is complete.
- `BBD-4502`: a digital lending service whose licence and devices lines are estimates with no evidence. Two requests to the department.
- `BBD-4503`: a food waste pilot whose lines add up to USD 154,400.00 against USD 164,400.00 asked. BB-1 not met.
- `BBD-4504`: a night cleansing crew with a staff line at a pay scale point the scale does not hold. Cannot tell.
- `BBD-4599`: the system holds no such bid. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The budget panel decides the bid and settles a figure the papers cannot. The department sends the evidence asked for. The agent decides nothing and changes nothing.
