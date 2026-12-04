# Production Deferment Report

For one closed month of the Tolland Deep field, prepares the production deferment report from the deferment rules PDR-1 to PDR-4 as the company's hydrocarbons system measures them, so that the production manager sees the losses by cause, planned against unplanned, each figure with the loss records behind it, whether the losses explain the month's deferment, the facility uptime, and every loss with no cause code. It accepts nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The production engineer, once a month after the month is closed |
| How people meet it | Work Room, Automations: the production manager reads the result |
| Reads from | The company's hydrocarbons system: the month's planned and actual production, its loss records with their cause codes, the code library, and the system's measure of each cause, in one read |
| Changes | Saves a draft deferment report. No figure was accepted and no loss record was changed. |

## What it does

- Reads the month, every time, in one read: the month as held and what the system worked out.
- Gives one row for each cause code with losses, planned or unplanned, naming each loss record.
- Sets the loss records against the planned production less the actual, within a 2% tolerance.
- Marks a difference of exactly 2% as within the tolerance, with the system's sentence that says so.
- Names a loss record with no cause code the library holds as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: planned loss, unplanned loss, reconciled, unexplained gap, rules silent. It judges no rule again and works out no date or figure.
- Saves the deferment report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the production manager, the deferment rules are silent; for the production manager, deferment the loss records do not explain; for the production manager, figures ready to accept.

## What it does not do

- Accept a figure or close the month.
- Change a loss record or give a loss a cause code.
- Say what caused a loss the records do not code.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft production deferment report. For the production manager. Not accepted.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Production Deferment Report".
- **The form.** One field, "Period": the month, for example 2026-10 or October 2026.
- **What else starts it.** Nothing else: it is started by hand for one month.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `2026-10`: losses by cause that explain the month's deferment. Proposal: for the production manager, figures ready to accept.
- `2026-09`: a difference of exactly 2% of the plan. Proposal: for the production manager, figures ready to accept.
- `2026-08`: a deferment the loss records do not explain. Proposal: for the production manager, deferment the loss records do not explain.
- `2026-07`: a loss record with no cause code. Proposal: for the production manager, the deferment rules are silent.
- `2026-11`: the system holds no such period. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production manager decides whether the figures are accepted, and what is done about a loss with no cause code or a deferment the losses do not explain. The agent decides nothing and changes nothing.
