# Turnaround Delay Review

Reviews one day's turnarounds at the home base, for the ground operations manager: each departure's off blocks against its scheduled time and, for a late one, the first milestone that ran late.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock each morning for the day before, or the ground operations manager from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's airport system: one read of the day with every turnaround measured |
| Changes | Saves a draft turnaround delay review on the day. It charges and changes nothing |

## What it does

- Reads one day's departures from Marlow Reach Airport with the seven milestones the ground handler recorded for each turnaround.
- Gives one row for each departure: off blocks against the scheduled departure and, for a late one, the first milestone that ran late, its standard time and by how many minutes.
- Names a late inbound as such: on blocks is the inbound aircraft's arrival on the stand.
- Marks a departure cannot tell where off blocks, or a milestone before the first late one, is not recorded.
- Saves the review as a draft and proposes what the ground operations manager looks at first.

## What it does not do

- Charge the ground handler, apply a penalty or dispute an invoice.
- Blame a person, name a cause the records do not show, or change a turnaround record.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the airport system's fields and sentences.
- The company's airport system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft turnaround delay review. For the ground operations manager. Not a charge to the handler.", a five-column table (the first column is # and the fifth is called Mark) with one row for each departure, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Turnaround Delay Review".
- **The form.** One field, "Day (leave empty for the day before)": the day, such as 2027-01-03 or 3 Jan 2027; left empty, the day before the company date.
- **What else starts it.** The clock starts it each morning with the field empty, for the day before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-11-29`: every departure on time; one off blocks exactly at the scheduled time.
- `2026-11-28`: catering done the first milestone late; late departures to review.
- `2026-11-27`: a late inbound and a late boarding; a late cleaning made up; late departures to review.
- `2026-11-26`: a late departure with cleaning done not recorded; turnaround records to complete.
- `2026-11-01`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The ground operations manager decides what is taken up with the ground handler, and has a missing turnaround record completed.
