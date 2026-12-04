# Analysis Query Check

Reads a drafted analysis with its query and prepares the check against the rules DT-AQ-1 to DT-AQ-5, so that the analyst decides what to fix from a complete picture: the tables against certification, the metric against its definition, each join against the unique key of the table it joins to, the standard filters, and the stated total against the certified figure, each with the sentence of the company's reporting and metrics system. It changes no analysis and shares nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when an analyst puts a drafted analysis forward for review |
| How people meet it | Work Room, Automations, with the form; the analyst reads the result |
| Reads from | The company's reporting and metrics system: the drafted analysis as written, with its query, its tables, its joins and its filters, with the check the system worked out, in one read |
| Changes | Saves a draft analysis query check. The analysis and its query are unchanged, and nothing is shared. |

## What it does

- Reads the drafted analysis, every time. One read gives the analysis as drafted (the analyst, the metric, the period, the tables, the expression, the joins, the filters, the stated total and the query) and what the system worked out: one standing and one sentence for each rule of the check.
- Writes one row for each rule, DT-AQ-1 to DT-AQ-5, with the system's sentence and its standing as the mark. It works out no figure, key or filter of its own.
- Names any table that is not certified, and any metric worked out otherwise than its definition.
- Names any join that multiplies rows, with the unique key it leaves out.
- Names any standard filter not applied.
- Gives the stated total against the certified figure, and treats a difference of exactly 0.5% as a match.
- Saves the analysis query check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change the analysis or its query.
- Share the analysis or send it to anyone.
- Give a corrected figure or rewrite the query.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the reporting and metrics system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft analysis query check. For the analyst. Not shared.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Analysis Query Check".
- **The form.** One field, "Analysis": the analysis's id.
- **What else starts it.** A webhook. When an analyst puts a drafted analysis forward for review, the arrival `analysis-drafted` calls the workflow's webhook with the analysis's id. On the simulated company, `POST /admin/simulate/analysis-drafted` makes one arrive, numbered from `DTAN-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTAN-101`: Net revenue by region from the daily revenue table: every rule met. Proposal: for the analyst, no departure found: the analysis can go to review as it is.
- `DTAN-102`: Net revenue by product line joined to the order lines on the order alone: the rows multiply. Proposal: for the analyst, fix the join that multiplies rows, then check the total again.
- `DTAN-103`: The first-time fix rate averaged where its definition weights it by visits. Proposal: for the analyst, work the metric out as its definition does, then check the total again.
- `DTAN-104`: Net revenue from the orders table with the cancelled orders left in. Proposal: for the analyst, add the standard filter, then check the total again.
- `DTAN-105`: Net revenue from a sandbox copy of the orders, 0.5% off the certified figure: matches, but not certified. Proposal: for the analyst, move the analysis onto certified tables before it is shared.
- `DTAN-499`: the system holds no such analysis. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The analyst decides what to fix and whether the analysis goes to review. The agent decides nothing, writes to no one and changes nothing.
