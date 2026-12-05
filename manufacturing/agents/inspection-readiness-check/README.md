# Inspection Readiness Check

When an inspection lot is created, sets out from the records of the company's QMS whether it is ready to inspect: the inspection plan at the revision the lot names, the specification revision of each characteristic, each gauge's calibration date against the day the lot is due, and the inspector's authorisation for the highest class of characteristic, each against the rules IK-1 to IK-5. So the quality engineer sees what to clear first. It starts and signs nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An inspection lot being created, or a quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the inspection lot as held, and the system's row for the plan, each specification, each gauge and the inspector, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft readiness check. The draft starts nothing and leaves the lot, plan, gauges and authorisations as they were |

## What it does

- Reads the inspection lot, every time. One read gives the lot as held and what the QMS worked out: a row for each point, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for the plan, each specification, each gauge and the inspector, in the system's order, with the system's sentence and its standing as the mark.
- Says what is not ready: a draft plan, a specification moved to another revision, a gauge due before the lot, an inspector not authorised.
- Says what cannot be told where a record is not held, and guesses nothing.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: not ready, items to clear; cannot tell, records missing; or ready to inspect.

## What it does not do

- Start or sign an inspection.
- Assign an inspector or pick another gauge.
- Change a plan or specification.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft inspection readiness check. For the quality engineer. Not started.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Inspection Readiness Check".
- **The form.** One field, "Inspection lot": the inspection lot's id.
- **What else starts it.** A webhook. When an inspection lot is created, the arrival `inspection-lot-created` calls the workflow's webhook with the lot's id. On the simulated company, `POST /admin/simulate/inspection-lot-created` makes one arrive, numbered from `ILT-7670`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `ILT-7601`: the CP-40 housing lot: plan released, specifications at the right revision, gauges in date and the inspector authorised. Proposal: ready to inspect.
- `ILT-7602`: one gauge is due for calibration the very day the lot is due, the other the day before. Proposal: not ready: items to clear before the inspection.
- `ILT-7603`: the bearing journal specification moved to revision B after the plan was written. Proposal: not ready: items to clear before the inspection.
- `ILT-7604`: the seal journal is critical and the inspector's critical authorisation lapses the day before the lot is due. Proposal: not ready: items to clear before the inspection.
- `ILT-7605`: the lot names a plan the QMS does not hold, so the gauges and the authorisation cannot be told. Proposal: cannot tell: records missing.
- `ILT-7606`: the plan is still a draft and nobody is assigned to inspect the lot. Proposal: not ready: items to clear before the inspection.
- `ILT-7699`: the system holds no such inspection lot. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality engineer starts the inspection, and clears what is not ready first. The agent decides nothing and starts nothing.
