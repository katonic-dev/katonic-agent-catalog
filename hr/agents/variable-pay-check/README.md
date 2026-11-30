# Variable Pay Check

After a quarter closes, checks each variable pay result of the quarter against its plan under the plan rules VP-1 to VP-8, one row for each result that needs a look, so that the reward manager corrects or releases the results before payment: the achievement, the payout curve and its cap, the proration for a joiner or a leaver, a leaver not eligible on the payment date, a manager's discretionary change with its approval, and the system's payout against the stated payout with the difference, as the company's payroll system works them out. A result and a second record that disagree, a case the plan says nothing on, and a leave given only as its category or a note withheld as holding personal details each take a row of their own. It changes no result, approves no discretion and pays nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the fifth working day after a quarter closes at 08:00, for that quarter, or the reward manager |
| How people meet it | A quarter's results: the Pay and time desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payroll system: the plan, the quarter's days and payment date, each result with the participant, any second record of the sales, any target changed, the stated payout, any discretionary change, the leave category, and the system's measure of each plan rule, in one read |
| Changes | Saves a draft variable pay check. The draft changes no result and pays nothing |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The check is a draft for the reward manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's payroll system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The quarter's read already gives the plan, every result, the participants from the register and the leave category, so the agent reads no single result or rule apart.
- The Pay and time desk, which sends the quarter, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_variable_pay_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft variable pay check. For the reward manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Result cell is never a dash) with one row for each row the system gives, and a last line that starts "Proposal:".
5. The fifteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Variable Pay Check (automation)".
- **The form.** One field, "Quarter, in words (leave empty for the last quarter closed)".
- **What a run does.** One work step hands the agent the message "Check variable pay results for" with that quarter. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, on the fifth working day after a quarter closes at 08:00, leaving the quarter empty. The payroll system reads an empty quarter as the last quarter closed, so the run checks the quarter that has just closed.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each quarter test, the draft the company holds after each, one run with the quarter left empty, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `the third quarter of 2026`: a payout exactly on the cap, one over the cap, a joiner not prorated, a leaver before the payment date, a discretionary change with no approval, a result the receivables extract disagrees with, and a target changed for a period of leave with a personal data point. Proposal: results to correct before payment.
- `the second quarter of 2026`: a move out of the plan within the company, which the plan says nothing on. Proposal: the rules do not cover it.
- `the first quarter of 2026`: a result and the receivables extract disagree. Proposal: the records disagree.
- `the fourth quarter of 2025`: four results that agree, one exactly at 80.0%. Proposal: every result agrees with the plan.
- `the fourth quarter of 2026`: the quarter has not closed. One sentence, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The reward manager reads the check, settles a disagreement between two records, approves a discretionary change and corrects or releases the results before payment. The plan's owner corrects a result. The agent decides nothing, judges no one and changes nothing.
