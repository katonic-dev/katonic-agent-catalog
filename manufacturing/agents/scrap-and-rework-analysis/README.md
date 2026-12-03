# Scrap and Rework Analysis

For a month, sets out from the company's MES what each work centre scrapped and reworked: the units scrapped against the units produced as a scrap rate, beside the work centre's target, and each entry with the operator's words, against the rules SR-1 to SR-4. So the quality manager starts the month's review from one page. It changes no entry and no count, estimates no rate and names no root cause.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The monthly clock, for the month that ended the day before, or a quality manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's MES: the month as held, and the system's row for each work centre with an entry, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft scrap and rework analysis. The draft changes no scrap entry and no production count |

## What it does

- Reads the month, every time. One read gives the month as held and what the MES worked out: a row for each work centre with an entry, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: above target, within target or cannot tell.
- Gives the units scrapped, reworked and produced and the scrap rate as the system gives them, with each entry and the operator's words.
- Treats a rate exactly on the target as within it, as the system does.
- Says that the rate cannot be told where no production count is recorded, and estimates none.
- Saves the analysis as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: cannot tell, production counts missing; scrap above target to look at; or every work centre within target.

## What it does not do

- Change a scrap entry, a production count or a target.
- Name a root cause or a remedy, or rank the work centres beyond what the system gives.
- Compare the month with another month.
- Work out a rate or a count of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the MES's fields and sentences.
- The company's MES, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft scrap and rework analysis. For the quality manager. Not acted on.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Scrap and Rework Analysis".
- **The form.** One field, "Month": the month, written as year and month, for example 2026-11.
- **What else starts it.** A clock. On the first day of each month at 07:00 the workflow starts once for the month that ended the day before, with the month as the value of the form's field. On 1 Dec 2026 the start is `2026-11`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `2026-11`: The CNC lathe cell scrapped 30 of 1,200 shafts, 2.50 per cent against a target of 2.00; the valve assembly bench sits exactly on its target. Proposal: scrap above target to look at.
- `2026-10`: The lathe at 1.82 per cent and the pump test rig exactly on its 0.50 per cent target; the entry of 31 Oct counts in October. Proposal: every work centre within target.
- `2026-09`: The moulding press scrapped 40 seal rings, but no production count is recorded for September, so its rate cannot be told. Proposal: cannot tell, production counts missing.
- `2026-08`: The paint booth scrapped 15 casings and reworked 20; only the 15 count as scrap, 2.50 per cent against a target of 1.00. Proposal: scrap above target to look at.
- `2026-01`: the system holds no such month. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality manager decides what is done about the scrap and who does it; entries and counts are recorded by the operators and the shift supervisors. The agent decides nothing and changes nothing.
