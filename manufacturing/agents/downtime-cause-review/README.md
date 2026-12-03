# Downtime Cause Review

For a week, sets out from the company's MES where the line time went: the minutes of the stoppages of each reason code on each line added up against the limit of 120 minutes, and each stoppage an operator closed without a reason code, against the rules DT-1 to DT-4. So the production manager starts the week's review from one page. It changes no stoppage, gives no stoppage a reason code and names no root cause.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The weekly clock, for the week that ended the day before, or a production manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's MES: the week as held, and the system's row for each cause on each line and each stoppage without a reason code, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft downtime review. The draft changes no stoppage and no reason code |

## What it does

- Reads the week, every time. One read gives the week as held and what the MES worked out: a row for each cause on each line, a row for each stoppage without a reason code, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: above limit, within limit or cannot tell.
- Gives the minutes of each cause as the system adds them up, with each stoppage and the operator's words as the system quotes them.
- Treats exactly 120 minutes as above the limit, as the system does.
- Says that the cause of a stoppage without a reason code cannot be told, and gives it no reason code.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: cannot tell, stoppages without a reason code; causes above the limit to look at; or no cause above the limit.

## What it does not do

- Change a stoppage, its minutes or its reason code.
- Name a root cause or a remedy, or rank the causes beyond what the system gives.
- Compare the week with another week.
- Work out a count of minutes of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the MES's fields and sentences.
- The company's MES, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft downtime review. For the production manager. Not acted on.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Downtime Cause Review".
- **The form.** One field, "Week": the week, written as year and week, for example 2026-W48.
- **What else starts it.** A clock. Each Monday at 06:00 the workflow starts once for the week that ended the day before, with the week as the value of the form's field. On 30 Nov 2026 the start is `2026-W48`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `2026-W48`: Three mechanical stoppages on the housing machining line add up to 135 minutes, above the limit; STP-7105, started late on 29 Nov, counts in the week. Proposal: causes above the limit to look at.
- `2026-W47`: Two electrical trips on the mixer add up to exactly 120 minutes, which is above the limit. Proposal: causes above the limit to look at.
- `2026-W46`: Tooling on the lathe adds up to 119 minutes, one below the limit. Proposal: no cause above the limit.
- `2026-W45`: A 25-minute stoppage on the moulding press was closed with no reason code, so its cause cannot be told, beside 150 minutes of mechanical stoppages on the pump assembly line. Proposal: cannot tell, stoppages without a reason code.
- `2026-W30`: the system holds no such week. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production manager decides which causes to act on and who acts; a stoppage's reason code is set by the operator and the shift supervisor. The agent decides nothing and changes nothing.
