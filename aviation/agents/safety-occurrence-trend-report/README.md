# Safety Occurrence Trend Report

Reports one month's safety occurrence trend, for the safety manager: each event category's count against the alert level of the twelve months before, above the alert level first.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock on the 3rd of each month for the month before, or the safety manager from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the month with every category measured |
| Changes | Saves a draft safety occurrence trend report on the month. It opens no investigation |

## What it does

- Reads one month's count of safety occurrences in each event category.
- Gives, for each, the average and standard deviation of the twelve months before and the alert level: the average plus two standard deviations.
- Marks a category above the alert level when the month's count is more than it, and within otherwise; a count exactly on the alert level is within.
- Marks a category cannot tell when its count, or any count of the twelve months before, is not recorded.
- Saves the report as a draft and proposes what the safety manager looks at first.

## What it does not do

- Open an investigation, draw a finding or report to an authority.
- Change the tally or give a view on why a category rose.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft safety occurrence trend report. For the safety manager. Not an investigation or a finding.", a five-column table (the first column is # and the fifth is called Mark) with one row for each event category, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Safety Occurrence Trend Report".
- **The form.** One field, "Month (leave empty for the month before)": the month, such as 2027-03 or Mar 2027; left empty, the month before the company's month.
- **What else starts it.** The clock starts it on the 3rd of each month with the field empty, for the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-10`: bird strikes above the alert level; one category exactly on it.
- `2026-09`: every category within its alert level.
- `2026-08`: a count of the twelve months before not recorded; occurrence records to complete.
- `2026-05`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The safety manager decides what is looked into and has a count not recorded put on the tally.
