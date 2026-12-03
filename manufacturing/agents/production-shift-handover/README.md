# Production Shift Handover

For a shift, sets out from the company's MES what the incoming shift supervisor picks up: each line's output against its plan, any line with a stoppage still open at the end of the shift, and each quality hold still open, with the outgoing supervisor's note, against the rules SH-1 to SH-4. So the next shift starts from one page. It changes no count, closes no stoppage, releases no hold and assigns no work.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The shift clock, once for each plant as a shift ends, or a shift supervisor starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's MES: the shift as held, and the system's row for each line and each open hold, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft shift handover. The draft changes no count, stoppage or hold |

## What it does

- Reads the shift, every time. One read gives the shift as held and what the MES worked out: a row for each line and each open hold, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: on plan, behind plan, stopped, cannot tell or on hold.
- Gives each line's output and plan and the percentage as the system gives them.
- Treats exactly 95 per cent of plan as on plan, and a hold released before the end of the shift as not carried over, as the system does.
- Says that a line's output cannot be told where no count is recorded, and estimates none.
- Saves the handover as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a line stopped to pick up; cannot tell, output counts missing; lines behind plan; holds to carry over; or every line on plan.

## What it does not do

- Change a count, close a stoppage or release a hold.
- Assign work to a person or a line.
- Name a cause of a stoppage or a shortfall.
- Work out a percentage or a count of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the MES's fields and sentences.
- The company's MES, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft shift handover. For the incoming shift supervisor. Nothing changed.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Production Shift Handover".
- **The form.** One field, "Shift": the shift's id.
- **What else starts it.** A clock. At 05:45, 13:45 and 21:45 each day the workflow starts once for each plant, for the shift that is ending, with the shift's id as the value of the form's field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `SFT-3101`: The early shift at Ostler Lane Works: every line on plan, the pump assembly line at exactly 95 per cent; the test rig hold was released at 09:00, before the end. Proposal: every line on plan.
- `SFT-3102`: The late shift: the housing machining line made 100 of 120; the test rig hold is carried over, the drive shaft hold released at 20:00 is not. Proposal: lines behind plan.
- `SFT-3103`: The early shift at Fenmarch Works: the moulding press has been down since 13:20 and is still down at the end. Proposal: a line stopped to pick up.
- `SFT-3104`: The late shift at Fenmarch Works: no count for the moulding line, so its output cannot be told. Proposal: cannot tell, output counts missing.
- `SFT-3105`: The night shift: every line on plan, and the test rig hose hold still open at 06:00. Proposal: holds to carry over.
- `SFT-3199`: the system holds no such shift. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The incoming shift supervisor decides what the shift picks up first and who does it; counts and stoppages are recorded by the operators, and holds are raised and released by quality. The agent decides nothing and changes nothing.
