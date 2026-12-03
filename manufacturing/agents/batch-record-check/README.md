# Batch Record Check

For a closed batch record of the seal compound, sets out from the company's MES whether the record is complete before the batch is reviewed for release: each step of the master recipe signed, a critical step by a second person, each raw material lot released by the day of the batch, and each test result against its limits, against the rules BR-1 to BR-4. So the quality assurance reviewer starts from one page. It releases no batch, signs no step and changes no result.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A batch record being closed, or a quality assurance reviewer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's MES: the batch record as held, and the system's row for each step, each lot and each test, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft batch record check. The draft releases no batch, signs no step and changes no result |

## What it does

- Reads the batch record, every time. One read gives the record as held and what the MES worked out: a row for each step, each lot and each test, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: signed, unsigned, released, not released, within, outside or cannot tell.
- Treats a critical step signed twice by the same person as unsigned, as the system does.
- Treats a lot released on the day of the batch as released, and a result exactly on a limit as within, as the system does.
- Says that a test with no result recorded cannot be told, and gives no result.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a test outside its limits; record incomplete; cannot tell, test results missing; or record complete, ready for review.

## What it does not do

- Release, hold or reject a batch.
- Sign a step, release a lot or record a test result.
- Name a cause of a result outside its limits.
- Work out a limit or a date of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the MES's fields and sentences.
- The company's MES, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft batch record check. For the quality assurance reviewer. Not a release.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Batch Record Check".
- **The form.** One field, "Batch record": the batch record's id.
- **What else starts it.** A webhook. When a batch record is closed, the arrival `batch-record-closed` calls the workflow's webhook with the record's id. On the simulated company, `POST /admin/simulate/batch-record-closed` makes one arrive, numbered from `BR-4170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `BR-4101`: A seal compound batch with every signature, every lot released and hardness, viscosity and specific gravity within their limits. Proposal: record complete, ready for review.
- `BR-4102`: Hardness 76 Shore A against limits of 65 to 75. Proposal: a test outside its limits.
- `BR-4103`: The curative step was signed and checked by the same operator, so it has no second signature. Proposal: record incomplete.
- `BR-4104`: The curative lot LOT-7705 is in quarantine; the oil lot was released on the day of the batch, which counts; viscosity sits exactly on its upper limit. Proposal: record incomplete.
- `BR-4105`: No viscosity result is recorded, so it cannot be told. Proposal: cannot tell, test results missing.
- `BR-4199`: the system holds no such batch record. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality assurance reviewer decides whether the batch is released; steps are signed by the operators and the shift supervisor, and lots are released by quality. The agent decides nothing and changes nothing.
