# Well Test Validation

For one well test of a Tolland Alpha well, sets out the test against the well test validation rules WTV-1 to WTV-5 as the company's hydrocarbons system measures them, so that the production engineer sees whether the test ran long enough, ended stable, recorded every separator reading and agrees with the well's earlier accepted test, and whether it is valid for allocation. It accepts nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The production engineer, when a well test comes in |
| How people meet it | Work Room, Automations: the production engineer reads the result |
| Reads from | The company's hydrocarbons system: the well test with its duration, stable period and separator readings, the well's earlier tests, and the system's measure of each rule, in one read |
| Changes | Saves a draft test validation. No test was accepted or rejected. |

## What it does

- Reads the well test, every time, in one read: the well test as held and what the system worked out.
- Gives one row for each rule, with the figures the system gives.
- Sets the oil rate against the well's latest accepted test before it.
- Marks a test of exactly 12 hours as meeting the duration rule, with the system's sentence that says so.
- Names a test taken by a method the rules do not cover as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, not met, missing, to query, no earlier test, rules silent. It judges no rule again and works out no date or figure.
- Saves the test validation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the production engineer, the test rules are silent; for the production engineer, not valid for allocation; for the production engineer, a change to query before use; for the production engineer, valid for allocation.

## What it does not do

- Accept or reject a well test.
- Change or fill in a reading.
- Say why a well's rate changed.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft well test validation. For the production engineer. The test is not accepted or rejected.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Well Test Validation".
- **The form.** One field, "Well test": the well test's id, for example WTR-1203.
- **What else starts it.** Nothing else: it is started by hand for one well test.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `WTR-1203`: a valid test of exactly 12 hours. Proposal: for the production engineer, valid for allocation.
- `WTR-1204`: a test too short and not stable long enough. Proposal: for the production engineer, not valid for allocation.
- `WTR-1206`: a rate 30% over the earlier accepted test. Proposal: for the production engineer, a change to query before use.
- `WTR-1207`: a test by a multiphase meter. Proposal: for the production engineer, the test rules are silent.
- `WTR-1208`: a test with no gas rate recorded. Proposal: for the production engineer, not valid for allocation.
- `WTR-1299`: the system holds no such well test. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production engineer decides whether the test is used for allocation, and what is done about a test taken by another method. The agent decides nothing and changes nothing.
