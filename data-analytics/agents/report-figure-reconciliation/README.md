# Report Figure Reconciliation

Reads two reports that show different figures for the same measure and month, and prepares the reconciliation against the rules DT-RC-1 to DT-RC-6, so that the analyst rules from a complete picture: the part of the gap made by the reports' filters, timing, date basis, source table and definition, each with its size as the warehouse measured it, and what is left unexplained, each with the sentence of the company's reporting and metrics system. It rules on neither figure.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when someone raises two reports that disagree on a figure |
| How people meet it | Work Room, Automations, with the form; the analyst reads the result |
| Reads from | The company's reporting and metrics system: the reconciliation request as raised, with how each report reads the measure, its figure and the measured effect of each difference, and the reconciliation the system worked out, in one read |
| Changes | Saves a draft report figure reconciliation. Both reports are unchanged, and neither figure is ruled right. |

## What it does

- Reads the reconciliation request, every time. One read gives the request as raised (the measure, the month, the two reports and how each reads it) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, DT-RC-1 to DT-RC-6, with the system's sentence and its standing as the mark. It works out no part of its own.
- Gives, for each way the reports differ, how each reads the measure and the size of the part, signed as B less A.
- Gives what is left of the gap after the parts, and treats USD 1.00 or less either way as explained.
- Saves the report figure reconciliation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Say which figure is right.
- Give a cause for what is left unexplained.
- Change either report.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the reporting and metrics system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft report figure reconciliation. For the analyst. Not ruled.", a five-column table (#, Rule, What the two reports show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Report Figure Reconciliation".
- **The form.** One field, "Reconciliation request": the reconciliation request's id.
- **What else starts it.** A webhook. When someone raises two reports that show different figures for the same measure, the arrival `figures-differ` calls the workflow's webhook with the reconciliation request's id. On the simulated company, `POST /admin/simulate/figures-differ` makes one arrive, numbered from `DTRC-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTRC-501`: Daily orders against regional sales for the same month: a filter and a refresh time explain the whole gap. Proposal: for the analyst, rule which figure is right from the parts set out.
- `DTRC-502`: Daily orders against the month-end close: date basis, source table and definition. Proposal: for the analyst, rule which figure is right from the parts set out.
- `DTRC-503`: The same two dashboards a month earlier: 1,250 dollars of the gap left unexplained. Proposal: for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which figure is right.
- `DTRC-504`: Regional sales against the target tracker: one dollar left, exactly the allowance. Proposal: for the analyst, rule which figure is right from the parts set out.
- `DTRC-499`: the system holds no such reconciliation request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The analyst rules which figure is right, and traces any remainder not explained. The agent decides nothing, writes to no one and changes nothing.
