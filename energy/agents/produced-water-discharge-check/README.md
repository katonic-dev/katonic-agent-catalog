# Produced Water Discharge Check

For one closed month, sets out the produced water discharged against the produced water rules PWD-1 to PWD-4 as the company's HSE system measures them, so that the environmental adviser sees each oil-in-water sample over the spot limit, the volume-weighted monthly average against its limit, and each sampling week with water discharged and no sample. It reports nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The environmental adviser, once a month |
| How people meet it | Work Room, Automations: the environmental adviser reads the result |
| Reads from | The company's HSE system: the month's discharge volume and oil-in-water sample of each sampling week, with the analysis method, and the system's measure of each rule, in one read |
| Changes | Saves a draft discharge check. Nothing was reported to any authority and no discharge record was changed. |

## What it does

- Reads the month, every time, in one read: the month as held and what the system worked out.
- Gives one row for each sample over the limit, or one for the samples within it, and one for the monthly average.
- Names each sampling week with water discharged and no sample.
- Marks a monthly average of exactly 30 mg/l as within the limit, with the system's sentence that says so.
- Names a sample by another method as rules silent and leaves it out of the average.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: within limit, over limit, missing sample, rules silent. It judges no rule again and works out no date or figure.
- Saves the discharge check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the environmental adviser, the produced water rules are silent; for the environmental adviser, limits exceeded or samples missing; for the environmental adviser, the month within the permit.

## What it does not do

- Report to an authority.
- Change a sample or a discharge record, or estimate a missing sample.
- Say why a sample was over the limit.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the HSE system's fields and sentences.
- The company's HSE system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft produced water discharge check. For the environmental adviser. Nothing is reported.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Produced Water Discharge Check".
- **The form.** One field, "Period": the month, for example 2026-10 or October 2026.
- **What else starts it.** Nothing else: it is started by hand for one month.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `2026-10`: a month within the permit. Proposal: for the environmental adviser, the month within the permit.
- `2026-09`: a monthly average of exactly the limit. Proposal: for the environmental adviser, the month within the permit.
- `2026-08`: a sample and the average over the limits. Proposal: for the environmental adviser, limits exceeded or samples missing.
- `2026-07`: a missing sample and a sample by another method. Proposal: for the environmental adviser, the produced water rules are silent.
- `2026-11`: the system holds no such period. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The environmental adviser decides what is reported, and what is done about a sample by another method. The agent decides nothing and changes nothing.
