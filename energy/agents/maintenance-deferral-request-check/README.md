# Maintenance Deferral Request Check

For one request to defer safety-critical maintenance, checks the request against the deferral procedure MDR-1 to MDR-5 as the company's integrity system measures it, so that the technical authority sees whether the request names its risk assessment and measures, whether the task was deferred before, how far the new date runs past the date the task is due now, and which signatures are still due. It grants nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The discipline engineer, when a deferral request is raised |
| How people meet it | Work Room, Automations: the technical authority reads the result |
| Reads from | The company's integrity system: the request with its risk assessment, measures and signatures, the work order it names with any earlier deferral, and the system's measure of each step, in one read |
| Changes | Saves a draft deferral check. No deferral was granted or refused and the work order is unchanged. |

## What it does

- Reads the deferral request, every time, in one read: the deferral request as held and what the system worked out.
- Gives one row for each step of the procedure.
- Names an earlier deferral of the same task, with its dates.
- Marks a deferral of exactly 90 days as within the limit, with the system's sentence that says so.
- Names a request for work not on a safety-critical element as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, missing, repeat deferral, too long, signature due, rules silent. It judges no rule again and works out no date or figure.
- Saves the deferral check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the technical authority, the deferral procedure is silent; for the technical authority, parts of the request missing; for the technical authority, a repeat or long deferral to weigh; for the technical authority, a request complete for the decision.

## What it does not do

- Grant or refuse a deferral.
- Sign a request or change a work order.
- Say that safety-critical work can safely wait.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the integrity system's fields and sentences.
- The company's integrity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft maintenance deferral request check. For the technical authority. The deferral is not granted.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Maintenance Deferral Request Check".
- **The form.** One field, "Deferral request": the deferral request's id, for example SDR-1801.
- **What else starts it.** Nothing else: it is started by hand for one deferral request.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `SDR-1801`: a complete request of exactly 90 days. Proposal: for the technical authority, a request complete for the decision.
- `SDR-1802`: a repeat deferral. Proposal: for the technical authority, a repeat or long deferral to weigh.
- `SDR-1803`: no risk assessment, no measure and a signature due. Proposal: for the technical authority, parts of the request missing.
- `SDR-1804`: work not on a safety-critical element. Proposal: for the technical authority, the deferral procedure is silent.
- `SDR-1805`: a deferral over 90 days. Proposal: for the technical authority, a repeat or long deferral to weigh.
- `SDR-1899`: the system holds no such deferral request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The technical authority decides whether the deferral is granted, and what is done about a request the procedure does not cover. The agent decides nothing and changes nothing.
