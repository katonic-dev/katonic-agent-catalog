# Fiscal Meter Verification Review

For one fiscal meter's review, sets out the meter against the meter verification rules FMV-1 to FMV-5 as the company's hydrocarbons system measures them, so that the measurement engineer sees whether the latest proving is in date, whether the meter factor lies within its limits and has not drifted, and whether the secondary instruments are calibrated in date. It corrects nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The measurement engineer, once a month |
| How people meet it | Work Room, Automations: the measurement engineer reads the result |
| Reads from | The company's hydrocarbons system: the meter's provings with their meter factors, the calibrations of its secondary instruments, and the system's measure of each rule, in one read |
| Changes | Saves a draft meter review. No correction was applied and no meter factor was changed. |

## What it does

- Reads the meter review, every time, in one read: the meter review as held and what the system worked out.
- Gives one row for each rule, with the provings, factors and calibrations the system names.
- Sets the latest meter factor against the one before it.
- Marks a proving exactly 30 days old as in date, with the system's sentence that says so.
- Names a meter the rules do not cover as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, out of date, outside limits, drifting, rules silent. It judges no rule again and works out no date or figure.
- Saves the meter review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the measurement engineer, the meter rules are silent; for the measurement engineer, meters to correct or prove; for the measurement engineer, the meter in order.

## What it does not do

- Apply a correction or change a meter factor.
- Re-allocate a volume.
- Say why a meter drifted.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft fiscal meter verification review. For the measurement engineer. No correction is applied.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Fiscal Meter Verification Review".
- **The form.** One field, "Meter review": the meter review's id, for example FMR-2101.
- **What else starts it.** Nothing else: it is started by hand for one meter review.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `FMR-2101`: a meter in order, proved exactly 30 days before. Proposal: for the measurement engineer, the meter in order.
- `FMR-2102`: a meter factor outside its limits and drifting. Proposal: for the measurement engineer, meters to correct or prove.
- `FMR-2103`: a proving and a calibration out of date. Proposal: for the measurement engineer, meters to correct or prove.
- `FMR-2104`: a meter the rules do not cover. Proposal: for the measurement engineer, the meter rules are silent.
- `FMR-2199`: the system holds no such meter review. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The measurement engineer decides any correction, when the meter is proved again, and what is done about a meter the rules do not cover. The agent decides nothing and changes nothing.
