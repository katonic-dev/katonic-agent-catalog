# Grant Monitoring Report Review

For one progress report a recipient has sent on a running grant, reviews it against the grant agreement: the payments made, each milestone as met, late, not reported or not yet due at the end of the period, and each budget line as on or off plan, so that the grants officer decides the next payment from one checked review. It never makes, holds back or claws back a payment.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The grants officer asking for the review of a progress report |
| How people meet it | The grants and procurement desk, or Work Room, Automations, with the form |
| Reads from | The authority's grants system: a progress report read against its grant agreement, in one read |
| Changes | Saves a draft review draft. No payment is made, held back or clawed back. |

## What it does

- Reads the report against its agreement, every time, in one read.
- Writes one row for the grant, one for the payments, one for each milestone and one for each budget line, with the system's sentence and standing.
- Marks a milestone due in the period that the report does not mention as not reported, and one due after the period as not yet due.
- Marks a line off plan only when more was spent than the line agreed.
- Where the report gives a milestone done after the report was received, shows both dates and chooses neither.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the grants officer.

## What it does not do

- Make, hold back or claw back a payment.
- Change the grant agreement or the report.
- Write to the recipient.

## What you set up

- No model: the workflow has no model step.
- The authority's grants system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_progress_report_review`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Grant Monitoring Report Review". One field, "Progress report": the progress report's id, such as GPR-8401.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft monitoring review. For the grants officer. No payment is made or held back.", a five-column table (the first column is # and the second is called Grant, milestone or line) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A progress report the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `GPR-8401`: two milestones met, the third due after the period, and every budget line within what was agreed.
- `GPR-8402`: the second milestone fell due in the period and is not reported; site clearance is USD 700.00 over its line.
- `GPR-8403`: the first milestone was done 12 days after it was due.
- `GPR-8404`: the report gives the trail published on a day after the report itself was received.
- `GPR-8499`: the system holds no such progress report. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The grants officer settles any dates that disagree, asks the recipient about anything not reported or off plan, and decides the next payment. The agent decides nothing and changes nothing.
