# Production Part Approval Check

When a supplier submits a part approval package, sets out from the records of the company's QMS the drawing at its current revision and each element the package's submission level requires, the dimensional results against every ballooned characteristic, the material results, the capability of each key characteristic, the control plan and the process flow, each present, missing or failing against the rules PA-1 to PA-5. So the supplier quality engineer decides from one check. It approves or rejects nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A supplier submitting a part approval package, or a supplier quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the part approval package as held, and the system's row for the drawing and each element, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft part approval check. The draft approves no part |

## What it does

- Reads the part approval package, every time. One read gives the package as held and what the QMS worked out: a row for the drawing and each element, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for the drawing and each element the level requires, with the system's sentence and its standing as the mark.
- Gives each failing or missing element with the balloons or documents behind it.
- Says where the drawing is not held, and guesses nothing.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: elements failing the drawing; elements missing for the level; cannot tell, records missing; or complete for the level, ready to decide.

## What it does not do

- Approve or reject a part.
- Write to a supplier.
- Change a drawing or a package.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft part approval check. For the supplier quality engineer. No part approved or rejected.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Production Part Approval Check".
- **The form.** One field, "Part approval package": the part approval package's id.
- **What else starts it.** A webhook. When a supplier submits a part approval package, the arrival `part-approval-submitted` calls the workflow's webhook with the package's id. On the simulated company, `POST /admin/simulate/part-approval-submitted` makes one arrive, numbered from `PAP-7970`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `PAP-7901`: the valve body package holds every level 3 element; one bore result sits on its limit and one index is exactly 1.67, both enough. Proposal: complete for the level, ready to decide.
- `PAP-7902`: the impeller vane thickness is thin and its capability index is low. Proposal: elements failing the drawing.
- `PAP-7903`: the seal package has no working length result and no control plan or process flow. Proposal: elements missing for the level.
- `PAP-7904`: the bolt set package was made to revision B; the drawing is now at revision C. Proposal: elements failing the drawing.
- `PAP-7905`: the 45 mm seal package has its dimensions but no material results. Proposal: elements missing for the level.
- `PAP-7906`: the level 1 impeller package names a drawing not on file. Proposal: cannot tell: records missing.
- `PAP-7999`: the system holds no such part approval package. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The supplier quality engineer approves or rejects the part. The agent decides nothing and changes nothing.
