# Annulus Pressure Review

For one annulus pressure survey of a Tolland Alpha well, sets out each annulus against the annulus pressure rules ANP-1 to ANP-4 as the company's integrity system measures them, so that the well integrity engineer sees every annulus over its maximum allowable pressure, every annulus building up again after a bleed-down, every day not read, and every annulus with no limit recorded. It declares nothing safe.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The well integrity engineer, each week |
| How people meet it | Work Room, Automations: the well integrity engineer reads the result |
| Reads from | The company's integrity system: the survey with each annulus's allowable pressure, daily readings and bleed-downs, and the system's measure of each annulus, in one read |
| Changes | Saves a draft annulus review. No annulus was bled and no well's status was changed. |

## What it does

- Reads the annulus survey, every time, in one read: the annulus survey as held and what the system worked out.
- Gives one or more rows for each annulus, with its readings of the last 7 days.
- Names a bleed-down after which the pressure has built back.
- Marks a reading of exactly the allowable pressure as within it, with the system's sentence that says so.
- Names an annulus with no allowable pressure as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: within limit, over limit, building up, readings missing, rules silent. It judges no rule again and works out no date or figure.
- Saves the annulus review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the well integrity engineer, the annulus rules are silent; for the well integrity engineer, annuli to act on; for the well integrity engineer, every annulus within its limit.

## What it does not do

- Declare a well safe or order a bleed-down.
- Change an allowable pressure or a reading.
- Estimate a reading for a day not read.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the integrity system's fields and sentences.
- The company's integrity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft annulus pressure review. For the well integrity engineer. No well is declared safe.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Annulus Pressure Review".
- **The form.** One field, "Annulus survey": the annulus survey's id, for example APS-1901.
- **What else starts it.** Nothing else: it is started by hand for one annulus survey.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `APS-1901`: every annulus within its limit, one exactly at it. Proposal: for the well integrity engineer, every annulus within its limit.
- `APS-1902`: an annulus over its limit and one building up after a bleed. Proposal: for the well integrity engineer, annuli to act on.
- `APS-1903`: an annulus with days not read. Proposal: for the well integrity engineer, annuli to act on.
- `APS-1904`: an annulus with no allowable pressure. Proposal: for the well integrity engineer, the annulus rules are silent.
- `APS-1999`: the system holds no such annulus survey. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The well integrity engineer decides what is done about each annulus, and about an annulus with no limit recorded. The agent decides nothing and changes nothing.
