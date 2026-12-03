# Research Grant Budget Check

Checks one research grant's spend against its approved budget and the funder's terms, one row for each rule GB-1 to GB-6, so that the research finance officer sees at once every heading over budget or within the funder's tolerance, every cost the terms exclude or say nothing of, every transaction without a category and any transaction outside the grant period, each with the sentence of the university's finance system and every amount. It moves, charges and refuses no cost.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The research office, before a grant's quarterly report to the funder, or a principal investigator |
| How people meet it | Work Room, Automations, with the form; the research finance officer reads the result |
| Reads from | The university's finance system: the grant as held, with its budget and every transaction, and the system's measure of each rule, in one read |
| Changes | Saves a draft grant budget check. The grant is unchanged; no cost is moved, charged or refused. |

## What it does

- Reads the grant, every time. One read gives the grant as held (the funder, the period, the budget by heading, every transaction) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, GB-1 to GB-6, with the system's sentence and its standing as the mark: within budget, within tolerance, over budget, allowed, not allowed, cannot tell or rules silent. It adds up no amount of its own.
- Marks a heading up to 10% over its budget, exactly 10% included, as within tolerance, and more than 10% over as over budget, as the system measures it.
- Marks a cost of a category the funder's terms say nothing of as rules silent, and a transaction with no category as cannot tell.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the research finance officer.

## What it does not do

- Move, charge, refuse or recode a cost, or change a budget.
- Guess a category for a transaction that has none.
- Decide a cost the funder's terms say nothing of.
- Add up or work out an amount or a share of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the finance system's fields and sentences.
- The university's finance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft grant budget check. For the research finance officer. Not issued.", a five-column table (#, Rule, What the grant shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Research Grant Budget Check".
- **The form.** One field, "Grant": the grant's id.
- **What else starts it.** A call. The research office calls the workflow's API with the grant's id before a quarterly report to the funder. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `GRT-5901`: Every heading within budget and every cost allowed. Proposal: for the research finance officer, within budget.
- `GRT-5902`: Equipment 8.0% over and travel exactly 10.0% over: both within tolerance. Proposal: for the research finance officer, within the tolerance.
- `GRT-5903`: Staff costs 15.0% over: GB-1 over budget. Proposal: for the research finance officer, a heading over budget.
- `GRT-5904`: TRN-59043, a dinner for the advisory board, is hospitality: GB-5 not allowed. Proposal: for the research finance officer, a cost the terms do not allow.
- `GRT-5905`: TRN-59053, an article processing charge, is a category the terms say nothing of: GB-5 rules silent. Proposal: for the research finance officer, the funder's terms do not cover it.
- `GRT-5906`: TRN-59063 has no cost category: GB-5 cannot tell. Proposal: for the research finance officer, transactions to complete.
- `GRT-5999`: the system holds no such grant. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The research finance officer decides on every heading over budget, every cost the terms exclude or say nothing of, and has every uncoded transaction coded. The agent decides nothing, moves no cost and writes to no one.
