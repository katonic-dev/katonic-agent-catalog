# Failed Pipeline Run Brief

Reads a failed run of a pipeline and prepares its brief against the rules DT-PF-1 to DT-PF-4, so that the data engineer decides from a complete picture: the failing step with its error from the run log, the code changes and the source schema changes the change log holds since the last good run, and the fix the known errors list gives for the error, each with the sentence of the company's pipelines and data quality system. It never reruns or redeploys a pipeline: the data engineer does.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when a run of a pipeline fails |
| How people meet it | Work Room, Automations, with the form; the data engineer reads the result |
| Reads from | The company's pipelines and data quality system: the failed run as logged, with its steps and log, the change log, and the known errors list, with the brief the system worked out, in one read |
| Changes | Saves a draft failed run brief. The run, the pipeline and its code are unchanged; nothing is rerun or redeployed. |

## What it does

- Reads the failed run, every time. One read gives the run as logged (the pipeline, when it started, its steps and its log) and what the system worked out: the pipeline with its owner, the last good run, and one standing and one sentence for each rule of the brief.
- Writes one row for each rule, DT-PF-1 to DT-PF-4, with the system's sentence and its standing as the mark: found, not found, changed, no change, not known, on file or not on file. It works out no step, change or fix of its own.
- Names the failing step with the kind of error and the error as the log gives it, and says so where no step recorded one.
- Lists the code changes and the source schema changes the change log holds between the last good run and the failed run, and says the changes are not known where no run of the log succeeded.
- Gives the fix the known errors list holds for the kind of error, and says so where none is on file.
- Saves the failed run brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Rerun or redeploy a pipeline.
- Change the pipeline's code, a grant or a source system.
- Write a fix that the known errors list does not give.
- Say that a change caused the failure.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft failed run brief. For the data engineer. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Failed Pipeline Run Brief".
- **The form.** One field, "Failed run": the failed run's id.
- **What else starts it.** A webhook. When the pipelines and data quality system records a failed run of a pipeline, the arrival `failed-run` calls the workflow's webhook with the failed run's id. On the simulated company, `POST /admin/simulate/failed-run` makes one arrive, numbered from `DTR-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTR-201`: A customer records load refused at its stage step after a source column was renamed: the failing step, the source schema change and the fix on file. Proposal: for the data engineer, weigh the suggested fix and decide whether to rerun.
- `DTR-202`: A forecast features build failing on a division by zero the day after a code change: the change is listed and no fix is on file. Proposal: for the data engineer, no fix is on file for the error: work out the fix before any rerun.
- `DTR-203`: A supplier records load refused access on every night of the log: the changes since the last good run are not known. Proposal: for the data engineer, the run log holds no good run: find when the pipeline last ran well before acting.
- `DTR-204`: A price list load that ended failed with every step succeeded: the failing step is not found, and the engineer looks into the run. Proposal: for the data engineer, the run log does not show the failing step: look into the run before acting.
- `DTR-499`: the system holds no such failed run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data engineer decides whether to take the suggested fix and whether to rerun the pipeline. The agent decides nothing, writes to no one and changes nothing.
