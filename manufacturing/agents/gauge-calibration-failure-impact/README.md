# Gauge Calibration Failure Impact

When a gauge fails its calibration, sets out from the records of the company's QMS what its measurements touched since its last good calibration: each inspection taken with the gauge, each lot those inspections passed, and the units shipped from each lot, to whom and when, each against the rules GI-1 to GI-5. So the quality engineer starts from one trace. It quarantines nothing and recalls nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A gauge failing its calibration, or a quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the calibration as held, and the system's row for the calibration, the last good calibration, each inspection and each lot, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft impact review. The draft quarantines nothing and leaves the inspections, lots and shipments as they were |

## What it does

- Reads the calibration, every time. One read gives the calibration as held and what the QMS worked out: a row for each point, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for the calibration, the last good calibration, each inspection and each lot, in the system's order, with the system's sentence and its standing as the mark.
- Names each lot shipped or partly shipped with its customers and dates.
- Says what cannot be told where the last good calibration or a lot is not held, and guesses nothing.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: shipped units to assess; cannot tell, records missing; lots in stock to assess; or nothing to trace.

## What it does not do

- Quarantine a lot or recall a unit.
- Tell a customer.
- Change an inspection result.
- Say whether a part was in fact good.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft calibration impact review. For the quality engineer. Nothing quarantined.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Gauge Calibration Failure Impact".
- **The form.** One field, "Calibration": the calibration's id.
- **What else starts it.** A webhook. When a gauge fails its calibration, the arrival `gauge-calibration-failed` calls the workflow's webhook with the calibration's id. On the simulated company, `POST /admin/simulate/gauge-calibration-failed` makes one arrive, numbered from `GCR-7470`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `GCR-7401`: the bore gauge GAU-311 failed; since its good calibration of 3 Aug 2026 it passed LOT-7411, all shipped to two customers, and LOT-7412, in stock. Proposal: shipped units to assess.
- `GCR-7402`: the micrometer GAU-312 failed; the one lot it passed since its last good calibration is still in stock. Proposal: lots in stock to assess.
- `GCR-7403`: the depth micrometer GAU-313 failed, but its one inspection was the day before its last good calibration: nothing to trace. Proposal: nothing to trace.
- `GCR-7404`: the thread plug gauge GAU-314 failed with no good calibration on file, so the measurements to trace cannot be told. Proposal: cannot tell: records missing.
- `GCR-7405`: the height gauge GAU-315 failed; an inspection on the very day of its last good calibration counts, and that lot is partly shipped. Proposal: shipped units to assess.
- `GCR-7406`: the bore gauge GAU-316 passed lot LOT-7469, which the QMS does not hold, so what was shipped cannot be told. Proposal: cannot tell: records missing.
- `GCR-7499`: the system holds no such calibration. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality engineer decides on any quarantine, recall or notice to a customer. The agent decides nothing, quarantines nothing and recalls nothing.
