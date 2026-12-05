# Billing & Revenue

After a bill cycle closes, reads the run that sets what the rating gives beside what was billed. It reads from each row's records why the row differs, puts the rows that share a likely cause in one group, and prepares draft findings for the revenue assurance team. Every amount and every total is the billing system's. It corrects no bill and says of no difference that it is an error.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A bill cycle closing: the comparison of that cycle starts the workflow. Staff can also start a run from Work Room, Automations |
| How people meet it | An application: the Revenue assurance desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's billing system: one revenue assurance run with every row and its records |
| Changes | Saves draft findings, and the system adds the count and the total of each group. The draft corrects no bill and marks no row |

## What it does

- Reads one run, named by its id, once. One read gives every row with its rated amount, its billed amount, its difference, whether it is within tolerance, and what its records say: the plan, a change of plan with the working, the rating rules with their dates, each usage record with the day it was loaded, the billed lines and the discounts.
- Reads from those records why a row differs, by one order of questions over the system's facts: a rating rule that had ended before the usage, a plan changed in the period, usage loaded after the close, a billed line with no usage record, a discount applied twice.
- Puts the rows that share a likely cause in one group, and every row of the run in one group. A group is a likely cause, never a cause that was found and never an error.
- Keeps apart what is no finding: a row the system marks as within tolerance (exactly USD 0.01 is within), and a change of plan whose billed amount equals the working.
- Says so where the records of a row show no cause, and guesses none. A difference of USD 0.02 is over the tolerance and is not called rounding.
- Says in the system's own sentence when the comparison is not complete, and marks every group of such a run incomplete.
- Writes one table row for each group, with the system's sentences in full and one mark: likely cause shown, no cause shown, explained, within tolerance or incomplete.
- Saves the findings as a draft. The billing system adds the count and the total of each group, and the table gives them as the system gave them. It adds up nothing itself.
- Says the findings were saved only if the system's reply says so.
- Ends with one proposal line that names the next step for the team, the first of five that fits: load the usage file the run names and run the comparison again, for a comparison that is not complete; nothing to act on, where no difference is over the tolerance; look into the rows whose records show no cause first; check the largest group with a likely cause first; or nothing to act on, where the records explain every difference over the tolerance. Code picks it from the run and fills in its rows, dates and cause. It decides nothing.

## What it does not do

- Correct a bill or record a correction. A named member of the revenue assurance team does that.
- Refund or charge a customer, or name the customers to refund.
- Call a difference an error, say which of two amounts is the right one, or say how much revenue was lost. The team decides what is an error.
- Work out an amount, a difference or a total of its own, or decide whether a row is within tolerance.
- Guess a cause the records do not show.
- Answer a question after the findings. A workflow does one job on one message.

## What you set up

- The operator's billing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The workflow calls the read of a run and the draft save; the sum is for a reader who wants the total of chosen rows. Auto-approve the draft save before the first publish. The system also has an operation that records a correction to a bill. Do not attach it to this agent: it is a change for a named member of the revenue assurance team.
- No model: the workflow has no model step.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) holds the steps in the form the builder's YAML editor reads.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the revenue assurance findings for run RA-4301.", with the run you want.

- `RA-4301`: the cycle that closed on 20 Nov 2026. 13 rows, net difference USD -29.27. Eight groups:
  - rows 1, 2 and 3: international calls rated under RR-08, which ended on 31 Oct 2026. 3 rows, USD -6.20.
  - row 5: the plan changed on 11 Nov 2026 and both plans were billed in full. 1 row, USD +24.00.
  - rows 6 and 7: roaming data rated and not billed, loaded after the close. 2 rows, USD -21.00.
  - row 8: a billed line with no usage record. 1 row, USD +5.40.
  - rows 9 and 10: one discount on record, two applied on the bill. 2 rows, USD -20.00.
  - rows 12 and 13: over tolerance, and the records show no cause. 2 rows, USD +3.52. Row 12 is USD +0.02, which is over the tolerance.
  - row 4: a change of plan whose billed amount equals the working. Explained, no finding.
  - row 11: USD +0.01, exactly on the tolerance. Within tolerance, no finding.
  Proposal: look into rows 12 and 13 first, the records show no cause.
- `RA-4302`: the cycle that closed on 20 Oct 2026. Two rows, both within tolerance. Nothing is raised. Proposal: nothing to act on, no difference is over the tolerance.
- `RA-4303`: the business accounts' cycle that closed on 25 Nov 2026. The usage file of 24 Nov 2026 was not loaded. The four rows are grouped and every group is marked incomplete. Proposal: load the usage file of 24 Nov 2026 and run the comparison again before deciding on any row.
- `RA-4399`: the system holds no such run. The run stops at the read and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The revenue assurance team reads the findings and decides what is an error. A named member of the team corrects a bill. Where the records show no cause, and where the comparison is not complete, the agent says so and the team looks. The agent decides nothing and corrects nothing.
