# Well Intervention Candidate List

For one monthly screen of the Tolland Deep field, sets out each well against the intervention candidate rules WIR-1 to WIR-4 as the company's hydrocarbons system measures them, so that the production engineer sees each well whose decline runs more than 10 points past its expected decline, with the test that confirms its rate and its past interventions and their cost, and each well left out and why. It proposes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The production engineer, once a month |
| How people meet it | Work Room, Automations: the production engineer reads the result |
| Reads from | The company's hydrocarbons system: the screen with each well's rates and expected decline, the well tests, the past interventions with their cost, and the system's measure of each well, in one read |
| Changes | Saves a draft candidate list. No intervention was proposed or approved and nothing was spent. |

## What it does

- Reads the intervention screen, every time, in one read: the intervention screen as held and what the system worked out.
- Gives one row for each well, with its decline against its expected decline.
- Names a recent intervention with its cost and the oil it added.
- Marks a decline exactly 10 points over as not more, with the system's sentence that says so.
- Names a well with no rate history as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: candidate, not a candidate, intervened recently, test needed, rules silent. It judges no rule again and works out no date or figure.
- Saves the candidate list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the production engineer, the candidate rules are silent; for the production engineer, candidate wells to choose from; for the production engineer, no candidate well this month.

## What it does not do

- Propose, rank or approve an intervention.
- Estimate a gain or a cost.
- Change a rate, a test or an intervention record.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft well intervention candidate list. For the production engineer. No intervention is proposed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Well Intervention Candidate List".
- **The form.** One field, "Intervention screen": the intervention screen's id, for example WIS-1601.
- **What else starts it.** Nothing else: it is started by hand for one intervention screen.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `WIS-1601`: a candidate, a well intervened recently and a well that needs a test. Proposal: for the production engineer, candidate wells to choose from.
- `WIS-1602`: a decline exactly 10 points over the expected. Proposal: for the production engineer, no candidate well this month.
- `WIS-1603`: a well with no rate history. Proposal: for the production engineer, the candidate rules are silent.
- `WIS-1604`: a candidate with an earlier intervention named. Proposal: for the production engineer, candidate wells to choose from.
- `WIS-1699`: the system holds no such intervention screen. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production engineer chooses which wells to propose, and what is done about a well with no rate history. The agent decides nothing and changes nothing.
