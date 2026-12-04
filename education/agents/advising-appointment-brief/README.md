# Advising Appointment Brief

Prepares a one-page brief of facts when an advising appointment is booked, so that the advisor comes to the meeting knowing where the student stands: the credits earned against those expected, the assessment deadlines within 14 days, any hold on the record and who placed it, and any extension or interruption request awaiting a decision, with the sentence of the university's records system. It gives no risk rating and contacts no student.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The records system, when an advising appointment is booked |
| How people meet it | Work Room, Automations, with the form; the advisor reads the result |
| Reads from | The university's records system: the advising appointment as held, the student's advising record, the open extension and interruption requests and the system's measure of each section, in one read |
| Changes | Saves a draft advising appointment brief. The student's record is unchanged; the brief rates no one and no one is contacted. |

## What it does

- Reads the advising appointment, every time. One read gives the appointment as held (the student, the advisor and the day) and what the system worked out: one standing and one sentence for each section.
- Writes one row for each section, ADB-1 to ADB-4 in order, with the system's sentence and its standing as the mark.
- Names every deadline, hold and open request, as the system does.
- Marks progress without the credits earned as cannot tell.
- Saves the advising appointment brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the advisor.

## What it does not do

- Rate a student, give a risk score or a view of the student.
- Contact a student or a member of staff.
- Lift a hold or decide a request.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft advising appointment brief. For the advisor. Facts only.", a five-column table (#, Section, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Advising Appointment Brief".
- **The form.** One field, "Advising appointment": the advising appointment's id.
- **What else starts it.** A call. The records system calls the workflow's API with the appointment's id when an advising appointment is booked. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `ADA-7901`: A part-time student on track, with a deadline due and an interruption request open. Proposal: for the advisor, the brief ready.
- `ADA-7902`: 20 credits short, a finance hold, two deadlines and an open request: facts, no rating. Proposal: for the advisor, the brief ready.
- `ADA-7903`: A deadline 20 days away is not in the brief: none due. Proposal: for the advisor, the brief ready.
- `ADA-7904`: No credits earned recorded while transfer credits await confirmation: cannot tell. Proposal: for the advisor, a record to confirm.
- `ADA-7905`: A deadline exactly 14 days after the appointment: included. Proposal: for the advisor, the brief ready.
- `ADA-7999`: the system holds no such advising appointment. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The advisor decides what to discuss with the student; the registry confirms the credits earned where none are recorded. The agent decides nothing and writes to no one.
