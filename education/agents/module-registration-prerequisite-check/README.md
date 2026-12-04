# Module Registration Prerequisite Check

Reads a module registration request against the module's prerequisites, the student's timetable and the places left, so that the registry officer sees at once what stands in the way: each prerequisite held, missing or not yet confirmed, any session that overlaps a module the student is registered for, and the places left, each with the sentence of the university's records system. It never registers or removes a student.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The registry, when a student asks to register for a module, or the registry officer |
| How people meet it | Work Room, Automations, with the form; the registry officer reads the result |
| Reads from | The university's records system: the request as held, the module's prerequisites, sessions and places, the student's results and registrations, and the system's measure of each, in one read |
| Changes | Saves a draft module registration check. The request is unchanged; no student is registered or removed. |

## What it does

- Reads the module registration request, every time. One read gives the request as held (the student and the module asked for) and what the system worked out: one standing and one sentence for each prerequisite, the timetable and the places.
- Writes one row for each prerequisite, in the module's order, then one for MRR-2 and a last one for MRR-3, with the system's sentence and its standing as the mark: held, missing, cannot tell, no clash, clash, places left or full.
- Marks a prerequisite whose mark is not confirmed as cannot tell, and counts no such mark as passed.
- Names each clash with the session of the module the student is registered for.
- Saves the module registration check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the registry officer.

## What it does not do

- Register or remove a student, or change a timetable.
- Count a mark an exam board has not confirmed.
- Write to a student.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft module registration check. For the registry officer. Not issued.", a five-column table (#, Prerequisite or rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Module Registration Prerequisite Check".
- **The form.** One field, "Module registration request": the module registration request's id.
- **What else starts it.** A call. The registry calls the workflow's API with the request's id when a student asks to register for a module. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `MRQ-6601`: Joss Penwick asks for MOD-309: MOD-302 held, sessions meet end to start, 2 places left. Proposal: for the registry officer, every prerequisite held, no clash and a place left.
- `MRQ-6602`: Benedikt Sorrell asks for MOD-309: MOD-302 at 35 (missing) and a clash with MOD-310. Proposal: for the registry officer, a prerequisite missing.
- `MRQ-6603`: Rafe Tolliver asks for MOD-311: MOD-301 at 58, not confirmed: cannot tell. Proposal: for the registry officer, a mark to confirm.
- `MRQ-6604`: Aled Brightwater asks for MOD-311: MOD-301 at exactly 40, sessions end to start, the last place. Proposal: for the registry officer, every prerequisite held, no clash and a place left.
- `MRQ-6605`: Safiya Rowntree asks for MOD-305: MOD-312 never taken (missing) and the module full. Proposal: for the registry officer, a prerequisite missing.
- `MRQ-6699`: the system holds no such module registration request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The registry officer decides whether a student is registered, waits for an exam board to confirm a mark, and settles a clash or a full module with the module leader. The agent decides nothing and writes to no one.
