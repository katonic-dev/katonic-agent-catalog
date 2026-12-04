# Exam Clash and Capacity Check

Reads a school's draft exam timetable against the exam timetabling rules ECR-1 to ECR-4, so that the exams officer sees at once what must change before it is published: each student group with two exams in one session or two on the same day, each room too small for the students registered on the module, and each exam without a room, a day or a session, with the sentence of the university's timetabling system. It never changes the timetable.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The exams officer, for a school's draft exam timetable |
| How people meet it | Work Room, Automations, with the form; the exams officer reads the result |
| Reads from | The university's timetabling system: the draft exam timetable as held, the student groups registered on each module, the rooms and the system's measure of each rule, in one read |
| Changes | Saves a draft exam clash check. The exam timetable is unchanged; no exam is moved and no room is booked. |

## What it does

- Reads the draft exam timetable, every time. One read gives the timetable as held (the school, the exam period and its exams, each with its module, groups, room, day and session) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, ECR-1 to ECR-4 in order, with the system's sentence and its standing as the mark: clear, clash, back to back, over capacity or cannot tell.
- Names every student group and exam in a clash or back to back, and every room too small with how many over.
- Marks an exam without a room, a day or a session as cannot tell.
- Saves the exam clash check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the exams officer.

## What it does not do

- Move an exam, book a room or publish the timetable.
- Write to a student or a member of staff.
- Count the students registered itself.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the timetabling system's fields and sentences.
- The university's timetabling system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft exam clash check. For the exams officer. Not published.", a five-column table (#, Rule, What the timetable shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Exam Clash and Capacity Check".
- **The form.** One field, "Exam timetable": the exam timetable's id.
- **What else starts it.** A call. The exams officer calls the workflow's API with the exam timetable's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `EXS-7201`: An exam in the afternoon and another the next morning, and rooms filled exactly: every rule clear. Proposal: for the exams officer, no clash found.
- `EXS-7202`: GRP-22 sits two exams on the morning of exam day 2: a clash. Proposal: for the exams officer, clashes to resolve.
- `EXS-7203`: GRP-12 sits two exams on exam day 1, and 76 students in a room for 40. Proposal: for the exams officer, exams back to back to review.
- `EXS-7204`: An exam on exam day 5 with no room: cannot tell. Proposal: for the exams officer, exams to complete.
- `EXS-7205`: Two groups, 42 students, in a room for 30: over capacity. Proposal: for the exams officer, rooms too small.
- `EXS-7299`: the system holds no such exam timetable. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The exams officer decides how each clash, pair back to back or room too small is resolved, and has the exams office complete any exam without a room, a day or a session. The agent decides nothing and writes to no one.
