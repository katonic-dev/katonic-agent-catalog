# Methane Leak Repair Follow-Up

For one leak detection survey, sets out each leak against the leak repair rules MLR-1 to MLR-4 as the company's HSE system measures them, so that the environmental adviser sees which first repair attempt, repair or re-survey is late or overdue against its deadline from the day the leak was found. It reports nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The environmental adviser, once a week |
| How people meet it | Work Room, Automations: the environmental adviser reads the result |
| Reads from | The company's HSE system: the leak detection survey with each leak's component, emission rate and dates found, attempted, repaired and re-surveyed, and the system's measure of each leak, in one read |
| Changes | Saves a draft leak follow-up. Nothing was reported to any authority and no repair record was changed. |

## What it does

- Reads the leak survey, every time, in one read: the leak survey as held and what the system worked out.
- Gives one row for each leak late or overdue, or one for a leak in time.
- Names the step, its date and the days from the leak being found.
- Marks a first attempt exactly 5 days after the leak was found as in time, with the system's sentence that says so.
- Names a leak with no emission rate as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: in time, late, overdue, rules silent. It judges no rule again and works out no date or figure.
- Saves the leak follow-up as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the environmental adviser, the leak rules are silent; for the environmental adviser, leaks late or overdue; for the environmental adviser, every leak in time.

## What it does not do

- Report a leak to an authority or close a leak.
- Change a repair record or estimate an emission rate.
- Say why a repair was late.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the HSE system's fields and sentences.
- The company's HSE system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft methane leak repair follow-up. For the environmental adviser. Nothing is reported.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Methane Leak Repair Follow-Up".
- **The form.** One field, "Leak survey": the leak survey's id, for example LDS-2301.
- **What else starts it.** Nothing else: it is started by hand for one leak survey.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `LDS-2301`: every leak in time, one attempt at exactly 5 days. Proposal: for the environmental adviser, every leak in time.
- `LDS-2302`: a late first attempt and an overdue repair. Proposal: for the environmental adviser, leaks late or overdue.
- `LDS-2303`: a repaired leak not re-surveyed. Proposal: for the environmental adviser, leaks late or overdue.
- `LDS-2304`: a leak with no emission rate. Proposal: for the environmental adviser, the leak rules are silent.
- `LDS-2399`: the system holds no such leak survey. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The environmental adviser decides what is chased, what is reported, and what is done about a leak with no emission rate. The agent decides nothing and changes nothing.
