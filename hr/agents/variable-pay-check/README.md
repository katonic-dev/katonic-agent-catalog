# Variable Pay Check

After a quarter closes, checks each variable pay result of the quarter against its plan under the plan rules VP-1 to VP-8, one row for each result that needs a look, so that the reward manager corrects or releases the results before payment: the achievement, the payout curve and its cap, the proration for a joiner or a leaver, a leaver not eligible on the payment date, a manager's discretionary change with its approval, and the system's payout against the stated payout with the difference, as the company's payroll system works them out. A result and a second record that disagree, a case the plan says nothing on, and a leave given only as its category or a note withheld as holding personal details each take a row of their own. It changes no result, approves no discretion and pays nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the fifth working day after a quarter closes at 08:00, for that quarter, or the reward manager |
| How people meet it | A quarter's results: the Pay and time desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payroll system: the plan, the quarter's days and payment date, each result with the participant, any second record of the sales, any target changed, the stated payout, any discretionary change, the leave category, and the system's measure of each plan rule, in one read |
| Changes | Saves a draft variable pay check. The draft changes no result and pays nothing |

## What it does

- Reads the quarter, every time. One read gives the plan and every result of the quarter as recorded, and what the system worked out: each result's achievement, the curve's factor, the payout before and after the cap, the proration, eligibility on the payment date, a discretionary change as a percent of the calculated payout, the system's payout against the stated payout, one row for each result that needs a look with a standing and a sentence, the summary and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: agrees, difference, not eligible, approval missing, disagree, rules silent or personal data point. It judges no row again and works out no achievement, factor, payout or proration.
- Marks a payout exactly on the cap as agrees. Gives no row for a result exactly at the 80.0% threshold, a zero below it, or a leaver whose leaving date is after the payment date, as the system does.
- Where a result and the receivables extract give a different actual sales figure, shows each account after its record and chooses neither.
- Where the plan holds nothing for a case, such as a target changed for a period of leave or a move out of the plan within the company, marks the row rules silent and shows each account.
- Gives a leave only as its category, and names a personal data point in a row of its own, without saying or guessing what a withheld note holds.
- Saves the check as a draft for the quarter, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every result agrees with the plan; results to correct before payment; the records disagree; or the rules do not cover it.

## What it does not do

- Change a result, set a payout, approve a discretionary change or pay anything.
- Work out an achievement, a factor, a payout or a proration of its own, or mark a row by its own reading.
- Say why a participant was on leave or what a withheld note holds.
- Use, guess or give age, sex, family, health or any other protected trait, judge a person, or name a motive.
- Write the reply with a model. Code writes every row and every line from the payroll system's fields and sentences.

## What you set up

- The company's payroll system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The quarter's read already gives the plan, every result, the participants from the register and the leave category, so the workflow reads no single result or rule apart.
- A tool approval policy that auto-approves `save_variable_pay_check`: it saves a draft only.
- The Pay and time desk, which sends the quarter, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `the third quarter of 2026`: a payout exactly on the cap, one over the cap, a joiner not prorated, a leaver before the payment date, a discretionary change with no approval, a result the receivables extract disagrees with, and a target changed for a period of leave with a personal data point. Proposal: results to correct before payment.
- `the second quarter of 2026`: a move out of the plan within the company, which the plan says nothing on. Proposal: the rules do not cover it.
- `the first quarter of 2026`: a result and the receivables extract disagree. Proposal: the records disagree.
- `the fourth quarter of 2025`: four results that agree, one exactly at 80.0%. Proposal: every result agrees with the plan.
- `the fourth quarter of 2026`: the quarter has not closed. The run ends with the system's sentence, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The reward manager reads the check, settles a disagreement between two records, approves a discretionary change and corrects or releases the results before payment. The plan's owner corrects a result. The agent decides nothing, judges no one and changes nothing.
