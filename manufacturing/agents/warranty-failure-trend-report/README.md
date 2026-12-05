# Warranty Failure Trend Report

Each month, sets out from the records of the company's QMS the warranty claims of the last six months on one finished item, by failed component and by build lot, each with its claims and their months in service, and lists each component with claims at or over its threshold and each lot with a claim rate of 2 per cent or more, against the rules WT-1 to WT-5. So the quality manager sees the warranty trend in one report. It accepts or rejects no claim.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The monthly clock, once for each warranty trend scope, or a quality manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the scope as held, and the system's row for each failed component and build lot, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft warranty failure trend report. The draft accepts or rejects no claim |

## What it does

- Reads the warranty trend scope, every time. One read gives the scope as held and what the QMS worked out for the company date: a row for each failed component and build lot, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each failed component and build lot, with the system's sentence and its standing as the mark.
- Lists each component and lot over threshold with its claims and their months in service.
- Names the claims outside the six months as not counted.
- Saves the report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: components or lots over threshold to review; cannot tell, records missing; or nothing over threshold in the six months.

## What it does not do

- Accept or reject a claim.
- Open a corrective action.
- Contact a customer.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft warranty failure trend report. For the quality manager. No claim accepted or rejected.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Warranty Failure Trend Report".
- **The form.** One field, "Warranty trend scope": the warranty trend scope's id.
- **What else starts it.** A clock. On the first working day of each month at 07:00 the clock starts one run for each warranty trend scope, with the scope's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `WFT-8801`: the CP-40's 32 mm seal failed four times in six months, three of them from one build lot. Proposal: components or lots over threshold to review.
- `WFT-8802`: two claims on the CP-65, each from a different component and lot, so nothing is over threshold. Proposal: nothing over threshold in the six months.
- `WFT-8803`: one valve claim has no failed component recorded and another names a lot with no units built held. Proposal: cannot tell: records missing.
- `WFT-8899`: the system holds no such warranty trend scope. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality manager decides what to look into. The agent decides nothing and changes nothing.
