# Daily Production Variance Report

For one daily production report of the Tolland Alpha installation, sets out each well's oil for the day against its expected rate as the company's hydrocarbons system measures it against the variance rules DPV-1 to DPV-4, so that the production engineer sees every well off target with the downtime and cause the operators recorded, a well off target with no cause recorded, and a well with no accepted well test. It changes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The production engineer, each morning once the day's production report is in |
| How people meet it | Work Room, Automations: the production engineer reads the result |
| Reads from | The company's hydrocarbons system: the day's production report, each well's well tests with the production engineer's decision on them, and the system's measure of each well, in one read |
| Changes | Saves a draft variance report. The report is unchanged: no well setting, target or forecast was changed. |

## What it does

- Reads the daily production report, every time, in one read: the daily production report as held and what the system worked out.
- Gives one row for each well, with its oil for the day, its expected rate, the well test it comes from and the difference in barrels and percent.
- Marks a well exactly 10% from its expected rate as on target, with the system's sentence that says so.
- Gives the downtime and cause the operators recorded for a well off target, and names a well off target with none recorded.
- Names a well with no accepted well test in the 90 days as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: on target, off target, no cause recorded, rules silent. It judges no rule again and works out no date or figure.
- Saves the variance report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the production engineer, the variance rules are silent; for the production engineer, wells off target to look into; for the production engineer, every well on target.

## What it does not do

- Change a well's setting, target or forecast.
- Give a cause the operators did not record.
- Ask anyone offshore to act.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft production variance report. For the production engineer. No well setting is changed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Daily Production Variance Report".
- **The form.** One field, "Daily production report": the daily production report's id, for example DPR-1101.
- **What else starts it.** Nothing else: it is started by hand for one daily production report.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `DPR-1101`: every well on target. Proposal: for the production engineer, every well on target.
- `DPR-1102`: a well off target with its downtime recorded, and a well exactly 10% under its expected rate. Proposal: for the production engineer, wells off target to look into.
- `DPR-1103`: a well off target with no cause recorded. Proposal: for the production engineer, wells off target to look into.
- `DPR-1104`: a well with no accepted well test in the 90 days. Proposal: for the production engineer, the variance rules are silent.
- `DPR-1199`: the system holds no such daily production report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production engineer decides what is looked into on each well, whether a well needs a new well test, and what is asked of the installation. The agent decides nothing and changes nothing.
