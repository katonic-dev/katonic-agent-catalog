# Academic Integrity Case Preparation

Sets out a referred academic integrity case against the procedure's steps AI-1 to AI-7, one row for each step, as the case file the academic integrity panel works from: whether the referral came within 10 working days of marking, the evidence with it, the notice to the student, the student's response within 10 working days, a panel of three none of whom marked the work or tutors the student, any earlier case and whether the work was a group's, each with the sentence of the university's records system. It finds nothing and decides nothing: the case is an allegation until the panel hears it.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The records system, when a referred case is set down for a panel |
| How people meet it | Work Room, Automations, with the form; the academic integrity officer reads the result |
| Reads from | The university's records system: the case as held, and the system's measure of each step of the procedure, in one read |
| Changes | Saves a draft case file. The case and its status are unchanged; nothing is found, decided or sent. |

## What it does

- Reads the case, every time. One read gives the case as held (the student, the course, the marker, the dates of marking, referral, notice and response, the evidence, the panel) and what the system worked out: one standing and one sentence for each step.
- Writes one row for each step, AI-1 to AI-7, with the system's sentence and its standing as the mark: in order, not in order, outstanding, rules silent or does not apply. It counts no working days of its own.
- Marks a referral on the 10th working day and a response on the last day as in order, with the system's sentence that says so.
- Marks a step that cannot be done yet, such as a response period still running, as outstanding.
- Marks group work, which the procedure says nothing of, as rules silent.
- Saves the case file as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who acts next: the academic integrity panel, or first the academic integrity officer.

## What it does not do

- Say or suggest that the student did what is alleged, or find a breach.
- Propose or apply a penalty or an outcome.
- Write to the student, the marker or the panel.
- Judge the work, the evidence or the student's response.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft case file. For the academic integrity panel. Not issued.", a five-column table (#, Step, What the case shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Academic Integrity Case Preparation".
- **The form.** One field, "Academic integrity case": the academic integrity case's id.
- **What else starts it.** A call. The records system calls the workflow's API with the case's id when a case is set down for a panel. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `AIC-5501`: Discrete Mathematics. Referred on the 10th working day and the response received on the last day: every step in order. Proposal: for the academic integrity panel, the case file is ready.
- `AIC-5502`: Early Modern Europe. Referred 12 working days after marking: AI-1 not in order; an earlier case, AIC-5390, is listed. Proposal: for the academic integrity officer, a step not in order.
- `AIC-5503`: Studio Practice 1. The response period runs to 9 Dec 2026 and no response is in: AI-4 outstanding. Proposal: for the academic integrity officer, a step still outstanding.
- `AIC-5504`: Statistics for Data Analytics. The marker, who is also the student's personal tutor, sits on the panel: AI-5 not in order. Proposal: for the academic integrity officer, a step not in order.
- `AIC-5505`: Foundations of Nursing Practice. Group work, which the procedure says nothing of: AI-7 rules silent. Proposal: for the academic integrity officer, the procedure does not cover it.
- `AIC-5599`: the system holds no such case. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The academic integrity panel hears the case and decides any finding and outcome. The academic integrity officer decides what is done about a step not in order or outstanding, and how a case the procedure says nothing of is handled. The agent decides nothing, writes to no one and changes nothing.
