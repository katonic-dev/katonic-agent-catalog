# Exam Board Marks Readiness Check

Reads every module an exam board will consider, with the marks entered, the moderation record and the log of mark changes, so that the exam board secretary sees before the papers go out what is not ready: each student without a mark, each module not moderated and each mark changed after moderation, with who changed it and why, each with the sentence of the university's records system. It never changes a mark or decides progression.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The exam board secretary, before the papers for a board are sent |
| How people meet it | Work Room, Automations, with the form; the exam board secretary reads the result |
| Reads from | The university's records system: the exam board as held, each module's marks, moderation and change log, and the system's measure of each module, in one read |
| Changes | Saves a draft exam board readiness check. The board's records are unchanged; no mark is changed and no progression is decided. |

## What it does

- Reads the exam board, every time. One read gives the board as held (the programme, the day it meets and each module with its marks, moderation and changes) and what the system worked out: one standing and one sentence for each module.
- Writes one row for each module, in the board's order, with the system's sentence and its standing as the mark: ready, marks missing, not moderated, changed after moderation or cannot tell.
- Names every student without a mark and every change after moderation, with the reason as logged.
- Marks a moderation still in progress, or a change on the day of the moderation, as cannot tell.
- Saves the exam board readiness check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the exam board secretary.

## What it does not do

- Change or enter a mark, or decide progression.
- Moderate a module, or say whether a change was right.
- Write to a student or a member of staff.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft exam board readiness check. For the exam board secretary. Not issued.", a five-column table (#, Module, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Exam Board Marks Readiness Check".
- **The form.** One field, "Exam board": the exam board's id.
- **What else starts it.** A call. The exam board secretary calls the workflow's API with the board's id before the papers are sent. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `EXB-6701`: Every module ready; one change made before moderation, so moderated. Proposal: for the exam board secretary, every module ready for the board.
- `EXB-6702`: Two marks missing on MOD-304 and MOD-312 not moderated. Proposal: for the exam board secretary, marks to enter before the board.
- `EXB-6703`: A MOD-301 mark changed from 52 to 58 after moderation. Proposal: for the exam board secretary, a mark change to review.
- `EXB-6704`: MOD-306's moderation is in progress: cannot tell. Proposal: for the exam board secretary, a record to confirm.
- `EXB-6705`: A MOD-307 mark changed on the moderation day: cannot tell which came first. Proposal: for the exam board secretary, a record to confirm.
- `EXB-6799`: the system holds no such exam board. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The exam board decides every mark and progression; the exam board secretary has missing marks entered, modules moderated and every change after moderation reviewed with the moderator. The agent decides nothing and writes to no one.
