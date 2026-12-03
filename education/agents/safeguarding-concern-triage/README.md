# Safeguarding Concern Triage

Sets out one safeguarding concern, as it was recorded, against the steps of the safeguarding procedure SP-1 to SP-6, so that the safeguarding lead sees at once which steps are on the record and in time and which are late or missing: the recording within 24 hours, the passing to the safeguarding lead, the account, the reporter, the answer on immediate danger and whether the procedure covers the person the concern is about. It hands the note to the safeguarding lead. It never assesses risk, never reads the account for meaning and never contacts anyone.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The student support office, when a safeguarding concern is recorded, or the safeguarding lead |
| How people meet it | Work Room, Automations, with the form; the safeguarding lead reads the result |
| Reads from | The university's student support system: the concern as recorded, without the account, and the system's measure of each step of the procedure, in one read |
| Changes | Saves a draft safeguarding note. The concern is unchanged; no risk is assessed and no one is contacted. |

## What it does

- Reads the concern, every time. One read gives the concern as recorded (who it is about, who raised it, when it was raised, recorded and passed on, and which parts of the form are filled in) and what the system worked out: one standing and one sentence for each step of the procedure.
- Writes one row for each step, SP-1 to SP-6, with the system's sentence and its standing as the mark: recorded, late, not recorded or rules silent.
- Counts exactly 24 hours as in time, as the system measures it.
- Marks a concern about someone who is not a student, which the procedure says nothing of, as rules silent.
- Saves the note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the safeguarding lead, who assesses the concern and decides every action.

## What it does not do

- Assess risk, grade a concern or say whether anyone is safe or at risk.
- Read, repeat or sum up the account in the reporter's words.
- Contact anyone: the student, the reporter, the emergency services or any other service.
- Decide how a concern the procedure does not cover is handled.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the student support system's fields and sentences.
- The university's student support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft safeguarding note. For the safeguarding lead. Not issued.", a five-column table (#, Step, What the record shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Safeguarding Concern Triage".
- **The form.** One field, "Safeguarding concern": the concern's id.
- **What else starts it.** A call. The student support office calls the workflow's API with the concern's id when a concern is recorded. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `SGC-6101`: Every step recorded; recorded exactly 24 hours after it was raised, which is in time. Proposal: for the safeguarding lead, every step recorded.
- `SGC-6102`: Recorded 30 hours after it was raised: SP-1 late. Proposal: for the safeguarding lead, a step recorded late.
- `SGC-6103`: Not passed to the safeguarding lead, and no account attached: SP-2 and SP-3 not recorded. Proposal: for the safeguarding lead, steps not recorded.
- `SGC-6104`: About a visitor to the library, who is not a student: SP-6 rules silent. Proposal: for the safeguarding lead, the procedure does not cover it.
- `SGC-6199`: the system holds no such concern. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The safeguarding lead assesses every concern, decides every action and decides how a concern the procedure does not cover is handled. The agent assesses no risk, reads no account and contacts no one.
