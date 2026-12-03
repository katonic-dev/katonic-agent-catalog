# Outpatient No-Show Review

For a week of outpatient clinics, sets out each appointment that was not attended against the missed appointment rules NS-1 to NS-4, one row for each, so that the outpatient manager sees at once who to rebook and who is at the discharge threshold: not counted where the hospital or the patient cancelled before it; rebook after a missed appointment; the discharge threshold after a second missed appointment in a row in the same pathway, except a child under 16 or a patient the register flags, who is rebooked; or cannot tell where no record shows the patient was told of the appointment. It books, cancels and discharges no one; the consultant decides discharge.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 08:00 for the week before, or the outpatient manager by hand for any week |
| How people meet it | A no-show review in Work Room, Automations |
| Reads from | The organisation's access system: the week's appointments, how each ended, when the patient was told of it, the missed appointment before it in its pathway, the patient's age and flag, and the system's measure of each, in one read |
| Changes | Saves a draft review. The draft books, cancels and discharges no one |

## What it does

- Reads the week, every time, by any of its days.
- Writes one row for each appointment not attended, in time order, with the system's sentence and its standing as the mark: rebook, discharge threshold, not counted or cannot tell.
- Never puts a child under 16, or a patient with the register's safeguarding or vulnerability flag, at the discharge threshold.
- Where no record shows the patient was told of the appointment, says whether it counts cannot be told.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the outpatient manager.

## What it does not do

- Discharge a patient, book, rebook or cancel an appointment, or write to a patient.
- Judge a patient for missing an appointment, or give clinical advice.

## What you set up

- No model: the workflow has no model step.
- The organisation's access system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`instructions.md`](instructions.md) sets the reply's shape: a "Summary" whose last line starts "Saved:", the heading "Draft outpatient no-show review. For the outpatient manager. Not issued.", a five-column table (#, Appointment, What the records show, Source, Mark), and a last line that starts "Proposal:".

- **The form.** One field, "Week (any day of it)".
- **No approval step.** The run saves a draft and changes nothing else.

## Try it

Against the simulated organisation, started with `HEALTH_TODAY=2026-11-30`.

- The week of `2 Nov 2026`: one appointment cancelled by the hospital, one by the patient before it, neither counted. Proposal: nothing to rebook.
- `9 Nov 2026`: two first missed appointments. Proposal: patients to rebook.
- `16 Nov 2026`: PAT-1103's second missed cardiology appointment in a row, the discharge threshold; PAT-1132, a child, also the second in a row and rebooked. Proposal: a patient at the discharge threshold.
- `23 Nov 2026`: a missed appointment with no record that the patient was told. Proposal: an appointment the records cannot settle.
- `4 Jan 2027`: the system holds no clinic that week. The run ends at the read with the system's own words, and nothing is saved.

## Where it stops for a person

The consultant decides whether a patient at the discharge threshold goes back to the referrer, the booking team rebooks, and the outpatient manager settles an appointment the records cannot settle. The agent decides nothing and changes nothing.
