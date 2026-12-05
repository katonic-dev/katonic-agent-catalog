# First Article Inspection Check

When a first article report of a new or changed part is submitted, sets out from the records of the company's QMS the drawing revision it was measured to and each ballooned characteristic of the drawing as in tolerance, out of tolerance or not measured, with each value's gauge checked for calibration on the day, against the rules FA-1 to FA-5. So the quality engineer decides from one check. It accepts or rejects nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A first article report being submitted, or a quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the first article report as held, and the system's row for the drawing and each characteristic, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft first article check. The draft accepts nothing |

## What it does

- Reads the first article report, every time. One read gives the report as held and what the QMS worked out: a row for the drawing and each characteristic, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for the drawing and each ballooned characteristic, with the system's sentence and its standing as the mark.
- Gives each value with its limits and gauge.
- Says where a value cannot be told, and why.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: inspected to the wrong revision; characteristics out of tolerance; characteristics not measured; cannot tell, records missing; or every characteristic in tolerance, ready to accept.

## What it does not do

- Accept or reject a first article.
- Change a drawing or a measurement.
- Release a part to production.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft first article check. For the quality engineer. Nothing accepted.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "First Article Inspection Check".
- **The form.** One field, "First article report": the first article report's id.
- **What else starts it.** A webhook. When a first article report is submitted, the arrival `first-article-submitted` calls the workflow's webhook with the report's id. On the simulated company, `POST /admin/simulate/first-article-submitted` makes one arrive, numbered from `FAI-8070`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `FAI-8001`: the new CP-65 housing measures in tolerance on every balloon; the bore sits on its upper limit, which is enough. Proposal: every characteristic in tolerance, ready to accept.
- `FAI-8002`: the changed CP-40 shaft has its seal journal undersize. Proposal: characteristics out of tolerance.
- `FAI-8003`: the changed CP-65 shaft report has no keyway width. Proposal: characteristics not measured.
- `FAI-8004`: the CP-40 housing was measured to revision C; the drawing is now at revision D. Proposal: first article inspected to the wrong revision.
- `FAI-8005`: the seal ring's inside diameter was taken with an inside micrometer past its calibration date. Proposal: cannot tell: records missing.
- `FAI-8006`: the shaft sleeve report names a drawing not on file. Proposal: cannot tell: records missing.
- `FAI-8099`: the system holds no such first article report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality engineer accepts or rejects the first article. The agent decides nothing and changes nothing.
