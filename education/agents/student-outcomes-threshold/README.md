# Student Outcomes Threshold Report

Reads the register's counts of each programme's entrants by status, so that the quality committee sees which programmes fall below the regulator's thresholds: for each programme of a school in one mode of study, the continuation and completion rates with the entrants they are on, set against the thresholds, each rate on too few entrants to judge, and each rate that entrants with no status could tip, with the sentence of the university's records system. It names no student and never changes a programme.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The planning office, for a school and a mode of study |
| How people meet it | Work Room, Automations, with the form; the quality committee reads the result |
| Reads from | The university's records system: the outcome report as held, the register's counts of each programme's entrants by status and the system's measure of each programme, in one read |
| Changes | Saves a draft student outcomes threshold report. No programme is changed; the report gives counts and rates only and names no student. |

## What it does

- Reads the outcome report, every time. One read gives the report as held (the school, the mode and its programmes) and what the system worked out: one standing and one sentence for each programme.
- Writes one row for each programme, in the report's order, with the system's sentence and its standing as the mark: at or above, below, too few to judge or cannot tell.
- Gives each rate with the entrants it is on and the threshold, as the system does.
- Marks a rate that entrants with no status could tip as cannot tell.
- Saves the student outcomes threshold report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the quality committee.

## What it does not do

- Name a student, or give anything but counts and rates.
- Change a programme, or report to the regulator.
- Work out a rate itself, or judge why a rate is low.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft student outcomes threshold report. For the quality committee. Counts and rates only.", a five-column table (#, Programme, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Student Outcomes Threshold Report".
- **The form.** One field, "Outcome report": the outcome report's id.
- **What else starts it.** A call. The planning office calls the workflow's API with the outcome report's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `OTR-7501`: A continuation rate exactly 80.0%, and a programme of 15 entrants: none below. Proposal: for the quality committee, every programme at or above.
- `OTR-7502`: Continuation 76.5% against 80.0%: below. Proposal: for the quality committee, programmes below a threshold.
- `OTR-7503`: Five entrants with no status could put the rate either side of 80.0%: cannot tell. Proposal: for the planning office, statuses to confirm.
- `OTR-7504`: BA Fine Art's completion 70.0% against 75.0%: below. Proposal: for the quality committee, programmes below a threshold.
- `OTR-7505`: Part-time thresholds of 60% and 55%: at or above. Proposal: for the quality committee, every programme at or above.
- `OTR-7599`: the system holds no such outcome report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The quality committee decides what follows for each programme below a threshold, and the planning office confirms the status of any entrant with none recorded. The agent decides nothing and writes to no one.
