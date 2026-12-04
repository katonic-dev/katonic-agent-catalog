# Exam Adjustment Arrangement List

Reads the adjustments recorded for the students sitting a school's draft exam timetable, so that the exams officer sees before the exams which arrangements are due and where the room booked falls short: for each student, the exam, the arrangements approved and whether the room provides them, each adjustment awaiting approval, and each exam with no room booked, with the sentence of the university's timetabling system. It never grants or changes an adjustment.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The exams officer, for a school's draft exam timetable |
| How people meet it | Work Room, Automations, with the form; the exams officer reads the result |
| Reads from | The university's timetabling system: the adjustment list as held, the adjustments recorded for students, the exams they sit, what each room provides and the system's measure of each, in one read |
| Changes | Saves a draft exam adjustment arrangement list. The adjustments and the exam timetable are unchanged; no adjustment is granted or changed and no room is booked. |

## What it does

- Reads the adjustment list, every time. One read gives the list as held (the draft exam timetable and each student with an adjustment, with the exam the student sits) and what the system worked out: one standing and one sentence for each student.
- Writes one row for each student, in the list's order, with the system's sentence and its standing as the mark: provided, not provided, not yet approved or cannot tell.
- Names each arrangement the room booked does not provide, and the room.
- Marks an exam without a room booked as cannot tell.
- Saves the exam adjustment arrangement list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the exams officer.

## What it does not do

- Grant, refuse or change an adjustment, or book a room.
- Judge a student's need, or say why an adjustment was approved.
- Write to a student.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the timetabling system's fields and sentences.
- The university's timetabling system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft exam adjustment arrangement list. For the exams officer. Not sent.", a five-column table (#, Student, What the timetable shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Exam Adjustment Arrangement List".
- **The form.** One field, "Adjustment list": the adjustment list's id.
- **What else starts it.** A call. The exams officer calls the workflow's API with the adjustment list's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `EAD-7301`: Step-free access and a small room of exactly 30: every arrangement provided. Proposal: for the exams officer, every arrangement provided.
- `EAD-7302`: Rest breaks in a room without a rest area, and a small room asked for in a lecture theatre. Proposal: for the exams officer, arrangements the room does not provide.
- `EAD-7303`: An exam with no room yet: cannot tell. Proposal: for the exams officer, exams without a room.
- `EAD-7304`: One adjustment still awaiting approval, and a computer asked for in a seminar room. Proposal: for the exams officer, arrangements the room does not provide.
- `EAD-7305`: Extra time only: nothing asked of the room. Proposal: for the exams officer, every arrangement provided.
- `EAD-7399`: the system holds no such adjustment list. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The exams officer decides how each arrangement the room does not provide is met and has a room booked for any exam without one; the disability adviser approves any adjustment awaiting approval. The agent decides nothing and writes to no one.
