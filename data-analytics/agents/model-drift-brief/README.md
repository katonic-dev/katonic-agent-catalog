# Model Drift Brief

Reads a deployed model's monitoring week and prepares its brief against the rules DT-DF-1 to DT-DF-3, so that the model owner decides from a complete picture: the population stability index of each input against the training baseline, the week's measure of performance against its baseline and the tolerance, and the retrain-or-hold note by the rule, each with the sentence of the company's model operations system. It never retrains or deploys a model.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The model operations system, when a deployed model's monitoring week is closed |
| How people meet it | Work Room, Automations, with the form; the model owner reads the result |
| Reads from | The company's model operations system: the monitoring week as closed, with each input's index against the training baseline and the week's measure of performance, with the brief the system worked out, in one read |
| Changes | Saves a draft model drift brief. The model, its deployment and its monitoring are unchanged; nothing is retrained or deployed. |

## What it does

- Reads the monitoring week, every time. One read gives the week as closed (the model, the dates, the inputs and the measure) and what the system worked out: one standing and one sentence for each rule of the brief.
- Writes one row for each rule, DT-DF-1 to DT-DF-3, with the system's sentence and its standing as the mark. It works out no index, measure or note of its own.
- Names each input that has drifted, and treats an index of exactly 0.2 as not drifted.
- Gives the week's measure against the training baseline and the tolerance, and says so where the outcomes are not yet on file.
- Gives the retrain-or-hold note by the rule, with why.
- Saves the model drift brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Retrain, redeploy or switch off a model.
- Change the model's monitoring.
- Guess a measure that is not on file.
- Say that drift alone means the model must be retrained.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the model operations system's fields and sentences.
- The company's model operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft model drift brief. For the model owner. Not issued.", a five-column table (#, Rule, What the monitoring shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Model Drift Brief".
- **The form.** One field, "Monitoring week": the monitoring week's id.
- **What else starts it.** A webhook. When the model operations system closes a deployed model's monitoring week, the arrival `monitoring-week` calls the workflow's webhook with the monitoring week's id. On the simulated company, `POST /admin/simulate/monitoring-week` makes one arrive, numbered from `DTO-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTO-101`: The weekly demand forecast with stable inputs and its error within tolerance: hold. Proposal: for the model owner, hold: no drop in performance.
- `DTO-102`: The late delivery risk model, with the carrier input drifted and its accuracy down: retrain to consider. Proposal: for the model owner, weigh retraining the model: the brief shows drift or a drop in performance.
- `DTO-103`: The service visit duration model, whose actual durations are not yet in: performance not measured. Proposal: for the model owner, hold, and read the performance when the outcomes of the week are on file.
- `DTO-104`: The stock-out risk model with one input drifted but its accuracy holding: hold. Proposal: for the model owner, hold: no drop in performance.
- `DTO-499`: the system holds no such monitoring week. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The model owner decides whether to retrain the model, hold it or take it out of service. The agent decides nothing, writes to no one and changes nothing.
