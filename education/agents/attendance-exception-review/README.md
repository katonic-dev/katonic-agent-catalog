# Student Attendance Exception Review

For one month, sets out every student's attendance against the attendance rules AR-1 to AR-5, one row for each student with attendance held, so that the student attendance officer sees the exceptions at once: the sessions attended as a percentage of the sessions counted, after authorised absences and sessions with no register are taken out, and the standing the records system works out. It contacts no student, warns no one and withdraws no one.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The student records system, when a month's registers close |
| How people meet it | Work Room, Automations, with the form; the student attendance officer reads the result |
| Reads from | The university's records system: the month's counts for each student, and the system's measure of each student's attendance, in one read |
| Changes | Saves a draft attendance review. No student is contacted, warned or withdrawn, and the attendance is unchanged. |

## What it does

- Reads the month, every time. One read gives each student's counts (sessions held, attended, authorised absences, sessions with no register) and what the system worked out: one standing and one sentence for each student.
- Writes one row for each student, with the system's sentence and its standing as the mark: clear, first threshold, second threshold, cannot tell or not monitored. It works out no percentage.
- Marks 80.0% as clear and 60.0% as the first threshold only, with the system's sentence that says so.
- Marks a student with more than a quarter of the registers missing as cannot tell, and never gives a percentage of its own.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the student attendance officer.

## What it does not do

- Contact a student, send a warning or start a withdrawal.
- Decide whether an absence is authorised.
- Complete a missing register or guess what it would show.
- Work out a percentage or a count of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft attendance review. For the student attendance officer. Not issued.", a five-column table (#, Student, What the attendance shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Student Attendance Exception Review".
- **The form.** One field, "Month": the month as year and month, YYYY-MM.
- **What else starts it.** A call. The records system calls the workflow's API with the month once its registers close. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the months below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `2026-09`: September 2026. Every monitored student clear; STU-24002 at 80.0% exactly is not below 80%. Proposal: for the student attendance officer, no threshold reached.
- `2026-10`: October 2026. STU-24002 at 52.5%, the second threshold; STU-24001 at 65.0% and STU-24003 at 60.0% exactly, the first threshold only. Proposal: for the student attendance officer, a second threshold reached.
- `2026-11`: November 2026. STU-24002 has 12 of 40 registers missing, cannot tell; STU-24011 has exactly a quarter missing and is still told; STU-24003 is at 80.0% after authorised absences. Proposal: for the student attendance officer, registers missing.
- `2026-12`: the system holds no attendance for that month. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The student attendance officer decides what follows each threshold and how missing registers are completed. The agent decides nothing, contacts no one and changes nothing.
