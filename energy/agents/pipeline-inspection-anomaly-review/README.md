# Pipeline Inspection Anomaly Review

For one inline inspection run, sets out each anomaly against the anomaly response rules PIA-1 to PIA-4 as the company's integrity system measures them, so that the pipeline integrity engineer sees every anomaly needing immediate response and every one to schedule, each with the date its response is due, the ones to monitor, and every feature the rules do not cover. It sets no operating pressure.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The pipeline integrity engineer, when an inspection report is received |
| How people meet it | Work Room, Automations: the pipeline integrity engineer reads the result |
| Reads from | The company's integrity system: the run with the pipeline's design data and its anomalies, and the system's measure of each anomaly, in one read |
| Changes | Saves a draft anomaly review. No operating pressure was set and no repair was ordered. |

## What it does

- Reads the inspection run, every time, in one read: the inspection run as held and what the system worked out.
- Gives one row for each anomaly, with its size and the response it needs.
- Gives the date each immediate or scheduled response is due.
- Marks metal loss of exactly 50% as scheduled, with the system's sentence that says so.
- Names a feature the rules do not cover as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: immediate, scheduled, monitor, rules silent. It judges no rule again and works out no date or figure.
- Saves the anomaly review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the pipeline integrity engineer, the anomaly rules are silent; for the pipeline integrity engineer, anomalies needing immediate response; for the pipeline integrity engineer, anomalies to schedule; for the pipeline integrity engineer, anomalies to monitor only.

## What it does not do

- Set or lower an operating pressure.
- Order a repair or change a due date.
- Say that a pipeline is fit for service.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the integrity system's fields and sentences.
- The company's integrity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft pipeline inspection anomaly review. For the pipeline integrity engineer. No operating pressure is set.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Pipeline Inspection Anomaly Review".
- **The form.** One field, "Inspection run": the inspection run's id, for example ILR-2001.
- **What else starts it.** Nothing else: it is started by hand for one inspection run.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `ILR-2001`: metal loss needing immediate response, and exactly 50% scheduled. Proposal: for the pipeline integrity engineer, anomalies needing immediate response.
- `ILR-2002`: a dent to schedule. Proposal: for the pipeline integrity engineer, anomalies to schedule.
- `ILR-2003`: a dent with metal loss. Proposal: for the pipeline integrity engineer, anomalies needing immediate response.
- `ILR-2004`: a feature the rules do not cover. Proposal: for the pipeline integrity engineer, the anomaly rules are silent.
- `ILR-2099`: the system holds no such inspection run. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The pipeline integrity engineer decides the response to each anomaly, any operating pressure, and what is done about a feature the rules do not cover. The agent decides nothing and changes nothing.
