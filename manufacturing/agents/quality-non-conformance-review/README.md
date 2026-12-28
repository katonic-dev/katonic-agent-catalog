# Quality Non-Conformance Review

For a non-conformance report, sets out from the company's QMS the paper the quality engineer decides the disposition from: each measurement against the specification, a measurement taken with a gauge out of calibration marked as one that cannot be told, the class of the characteristic, the quantity affected, the containment, whether a released rework instruction is on file, and the earlier reports on the same part and characteristic, each against the rules NC-1 to NC-8. It sets no disposition, releases no lot and names no cause.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A non-conformance report being raised, or a quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the report as held, and the system's row for each measurement and each point of the review, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft review. The draft sets no disposition and leaves the report and its status as they were |

## What it does

- Reads the report, every time. One read gives the report as held and what the QMS worked out: one row for each measurement and each point of the review, the headline, who decides and the proposal the rules give.
- Writes one row for each measurement with the system's sentence: within the specification, outside it by the amount the system gives, or cannot tell where the gauge was due for calibration before the day of the measurement or the QMS does not hold the specification the report names.
- Treats a value exactly on a limit as within, as the system does.
- Gives the class of the characteristic, the quantity, the containment and whether a released rework instruction is on file, and the earlier reports counted in the 90 days before.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line, the first that holds: cannot tell from the records; no measurement outside the specification; containment to record first; a critical characteristic, the review board decides; disposition to decide, rework instruction on file; or disposition to decide, no rework instruction on file.

## What it does not do

- Set a disposition: use as is, rework, scrap or return to the supplier.
- Record containment, release a held lot or close the report.
- Name a cause, a fault or a person to blame.
- Measure again, or judge a value taken with a gauge out of calibration.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft non-conformance review. For the quality engineer. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Quality Non-Conformance Review".
- **The form.** One field, "Non-conformance report": the report's id.
- **What else starts it.** A webhook. When a report is raised, the arrival `non-conformance-raised` calls the workflow's webhook with the report's id. On the simulated company, `POST /admin/simulate/non-conformance-raised` makes one arrive, numbered from `NCR-8170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `NCR-8101`: Bore diameter of CP-40 housings: two of three measurements outside, by 0.006 and 0.004 mm; RWI-8401 is on file; NCR-8111 counted, NCR-8112 not. Proposal: disposition to decide, rework instruction on file.
- `NCR-8102`: Seal journal of a CP-40 shaft, a critical characteristic, 0.003 mm under. RWI-8403 is a draft, so none on file. Proposal: the review board decides.
- `NCR-8103`: Stem seal rings too hard; no containment is recorded. Proposal: containment to record first.
- `NCR-8104`: CP-65 housing face to face length: 180.2 mm, exactly on the limit, is within. Proposal: no measurement outside the specification.
- `NCR-8105`: Flange thickness 18.14 mm, taken with GAU-305, due for calibration on 21 Nov 2026: cannot be told. Proposal: cannot tell from the records.
- `NCR-8199`: the system holds no such non-conformance report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality engineer decides the disposition, records any containment and arranges a new measurement where one cannot be told; the material review board decides on a critical characteristic. The agent decides nothing, sets no disposition and changes nothing.
