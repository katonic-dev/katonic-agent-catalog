# Graduation Requirements Audit

Reads a student's graduation application against the programme's requirements GRQ-1 to GRQ-4, one row for each, so that the awards officer sees at once what stands between the student and the award: the total credits passed, the required modules, the credits of the final year and any hold on the record, each with the sentence of the university's records system and every count. It clears no student to graduate and confers no award.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The registry, when a student applies to graduate, or the awards officer |
| How people meet it | Work Room, Automations, with the form; the awards officer reads the result |
| Reads from | The university's records system: the graduation application as held, the programme's requirements and the system's measure of each, in one read |
| Changes | Saves a draft graduation requirements audit. The application is unchanged; no student is cleared to graduate and no award is conferred. |

## What it does

- Reads the graduation application, every time. One read gives the application as held (the credits by year, passed, in progress and provisional, the required modules and any hold) and what the system worked out: one standing and one sentence for each requirement.
- Writes one row for each requirement, GRQ-1 to GRQ-4, with the system's sentence and its standing as the mark: met, unmet, in progress, cannot tell or rules silent.
- Marks a total that turns on marks an exam board has not confirmed as cannot tell, and counts no provisional mark as passed.
- Marks a required module the university no longer offers, with no substitute named, as rules silent.
- Saves the graduation requirements audit as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the awards officer.

## What it does not do

- Clear a student to graduate, confer an award or lift a hold.
- Count a provisional mark as passed, or name a substitute for a module.
- Write to a student.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft graduation requirements audit. For the awards officer. Not issued.", a five-column table (#, Requirement, What the record shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Graduation Requirements Audit".
- **The form.** One field, "Graduation application": the graduation application's id.
- **What else starts it.** A call. The registry calls the workflow's API with the application's id when a student applies to graduate. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `GRA-6301`: Nadia Quill: 360 credits passed, every required module, 120 in the final year, no hold. Proposal: for the awards officer, every requirement is met.
- `GRA-6302`: Teodor Malin: MOD-305 failed (GRQ-2 unmet) and a library hold RHD-6321 (GRQ-4 unmet). Proposal: for the awards officer, requirements unmet.
- `GRA-6303`: Corin Hask: 120 credits passed and 60 in progress against 180: in progress. Proposal: for the awards officer, requirements still in progress.
- `GRA-6304`: Ysolde Harrow: 160 passed and 20 provisional against 180: cannot tell. Proposal: for the awards officer, a record to confirm.
- `GRA-6305`: Hollis Drake: the required MOD-315 is no longer offered, no substitute named: rules silent. Proposal: for the awards officer, the requirements do not cover it.
- `GRA-6399`: the system holds no such graduation application. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The awards officer decides whether a student is cleared to graduate, has an exam board confirm provisional marks, decides on a required module no longer offered and settles any hold with the office that placed it. The agent decides nothing and writes to no one.
