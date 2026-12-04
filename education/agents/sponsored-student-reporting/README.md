# Sponsored Student Reporting Duty List

Reads the events recorded on sponsored international students' studies in a school for a month, so that the sponsor compliance officer sees every reporting duty at once: each withdrawal, interruption of studies, change of programme and non-enrolment with the day it must be reported by, any report overdue or made late, and each event that is not reportable, with the sentence of the university's records system. It never reports to the immigration authority and never judges a student.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The sponsor compliance officer, for a school and a month |
| How people meet it | Work Room, Automations, with the form; the sponsor compliance officer reads the result |
| Reads from | The university's records system: the reporting review as held, the events on the sponsored students' studies and the system's measure of each, in one read |
| Changes | Saves a draft sponsor reporting list. The review is unchanged; nothing is reported to the immigration authority and no student is judged. |

## What it does

- Reads the reporting review, every time. One read gives the review as held (the school, the month and its events) and what the system worked out: one standing and one sentence for each event.
- Writes one row for each event, in the review's order, with the system's sentence and its standing as the mark: report due, overdue, reported, reported late, not reportable or cannot tell.
- Gives the day each reportable event must be reported by, as the system counts it in working days.
- Marks an event recorded without the day it takes effect as cannot tell, with no deadline.
- Saves the sponsor reporting list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the sponsor compliance officer.

## What it does not do

- Report anything to the immigration authority, or write to a student.
- Judge a student, or say why an event happened.
- Count a deadline of its own.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft sponsor reporting list. For the sponsor compliance officer. Not sent.", a five-column table (#, Event, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Sponsored Student Reporting Duty List".
- **The form.** One field, "Reporting review": the reporting review's id.
- **What else starts it.** A call. The sponsor compliance officer calls the workflow's API with the review's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `SPS-7001`: A withdrawal due by 11 Dec 2026, an interruption overdue since 25 Nov 2026, a module change not reportable. Proposal: for the sponsor compliance officer, reports overdue.
- `SPS-7002`: A programme change reported in time, a non-enrolment with no day recorded: cannot tell. Proposal: for the sponsor compliance officer, an event day to confirm.
- `SPS-7003`: A withdrawal whose 10th working day is the day of the review: still due, not overdue. Proposal: for the sponsor compliance officer, reports due.
- `SPS-7004`: An interruption due by 20 Nov 2026 and reported on 28 Nov 2026: reported late. Proposal: for the sponsor compliance officer, a report made late.
- `SPS-7005`: A month with only a change of module: nothing to report. Proposal: for the sponsor compliance officer, nothing to report.
- `SPS-7099`: the system holds no such reporting review. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The sponsor compliance officer makes every report to the immigration authority, has the registry record the day an event takes effect, and acts on any report overdue or made late. The agent decides nothing and writes to no one.
