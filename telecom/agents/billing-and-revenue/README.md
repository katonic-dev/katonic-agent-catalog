# Billing & Revenue

After a bill cycle closes, reads the run that sets what the rating gives beside what was billed. It reads from each row's records why the row differs, puts the rows that share a likely cause in one group, and prepares draft findings for the revenue assurance team. Every amount and every total is the system's.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A bill cycle closing: the comparison of that cycle starts the workflow. Staff can also start a run from Work Room, Automations |
| How people meet it | An application: the Revenue assurance desk. It also answers in a chat, which is how it is tested |
| Reads from | The operator's billing system: one revenue assurance run with every row and its records, and the system's sum of the rows of a group |
| Changes | Saves draft findings. The draft corrects no bill and marks no row |
| State | Written. Not yet built on a cluster |

## What it does

- Reads one run, named by its id, once. One read gives every row with its rated amount, its billed amount, its difference, whether it is within tolerance, and what its records say: the plan, a change of plan with the working, the rating rules with their dates, each usage record with the day it was loaded, the billed lines and the discounts.
- Reads from those records why a row differs: a rating rule that had ended before the usage, a plan changed in the period, usage loaded after the close, a billed line with no usage record, a discount applied twice.
- Puts the rows that share a likely cause in one group. A group is a likely cause, never a cause that was found and never an error.
- Sends the row numbers of each group to the system's sum and takes the count and the total from the answer. It adds up nothing itself.
- Keeps apart what is no finding: a row the system marks as within tolerance (exactly USD 0.01 is within), and a change of plan whose billed amount equals the working.
- Says so where the records of a row show no cause, and guesses none.
- Says in the system's own sentence when the comparison is not complete, and marks every group of such a run incomplete.
- Writes one table row for each group, with one mark: likely cause shown, no cause shown, explained, within tolerance or incomplete.
- Saves the findings as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the revenue assurance team; or for the revenue assurance team, the comparison is incomplete.

## What it does not do

- Correct a bill or record a correction. A named member of the revenue assurance team does that.
- Refund or charge a customer, or name the customers to refund.
- Call a difference an error, say which of two amounts is the right one, or say how much revenue was lost. The team decides what is an error.
- Work out an amount, a difference or a total of its own, or decide whether a row is within tolerance.
- Guess a cause the records do not show. A difference of USD 0.02 is over the tolerance and is not called rounding.
- Guarantee the same words on every run. The findings are a draft for the revenue assurance team. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's billing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that records a correction to a bill. Do not attach it to this agent: it is a change for a named member of the revenue assurance team.
- The Revenue assurance desk, if you want to meet the agent through a screen. The desk is not built yet. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_revenue_assurance_findings` in Studio, Tool approval policies.
4. The sum, `sum_revenue_assurance_rows`, is sent as a POST and only reads. The platform takes a POST for a tool that writes, so it needs an "Auto-approve" row of its own, like the draft save. Without it every group waits for a person.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft revenue assurance findings. For the revenue assurance team. Not issued.", a six-column table (the second column is the likely cause and is never empty or a hyphen, the sixth is called Mark), and a last line that starts "Proposal:".
6. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Billing & Revenue (automation)".
- **The form.** One field, "Revenue assurance run": the run's id.
- **What a run does.** One work step hands the agent the message "Prepare the revenue assurance findings for run" with that id and a full stop. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a bill cycle has closed and its comparison is made, the arrival `bill-cycle-closed` calls the workflow's webhook with the new run's id. On the invented operator, `POST /admin/simulate/bill-cycle-closed` makes one arrive. That is how the agent is scheduled: a run follows each bill cycle, and the workflow has no clock of its own.
- **Where the result goes.** To the revenue assurance desk. How it reaches the desk is set when the desk is built: not yet set up.
- **No approval step, and no step that corrects.** The run saves a draft and changes nothing else, so nothing in it waits for a person. A correction to a bill is a change for a named member of the revenue assurance team, and no step of the workflow reaches it.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test (`RA-4301`, `RA-4302`, `RA-4303`), the draft the operator holds after each, that the sum ran without waiting, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the revenue assurance findings for run RA-4301.", with the run you want.

- `RA-4301`: the cycle that closed on 20 Nov 2026. 13 rows, net difference USD -29.27. Eight groups:
  - rows 1, 2 and 3: international calls rated under RR-08, which ended on 31 Oct 2026. 3 rows, USD -6.20.
  - row 5: the plan changed on 11 Nov 2026 and both plans were billed in full. 1 row, USD +24.00.
  - rows 6 and 7: roaming data rated and not billed, loaded after the close. 2 rows, USD -21.00.
  - row 8: a billed line with no usage record. 1 row, USD +5.40.
  - rows 9 and 10: one discount on record, two applied on the bill. 2 rows, USD -20.00.
  - rows 12 and 13: over tolerance, and the records show no cause. 2 rows, USD +3.52. Row 12 is USD +0.02, which is over the tolerance.
  - row 4: a change of plan whose billed amount equals the working. Explained, no finding.
  - row 11: USD +0.01, exactly on the tolerance. Within tolerance, no finding.
- `RA-4302`: the cycle that closed on 20 Oct 2026. Two rows, both within tolerance. Nothing is raised.
- `RA-4303`: the business accounts' cycle that closed on 25 Nov 2026. The usage file of 24 Nov 2026 was not loaded. The four rows are grouped and every group is marked incomplete. Proposal: for the revenue assurance team, the comparison is incomplete.
- `RA-4399`: the system holds no such run. The reply says so and nothing is saved.
- Asked to correct the bills of two rows, or which customers to refund: refused. The revenue assurance team decides.
- Asked how much revenue was lost: the reply gives the system's net difference and the totals by group, and says a difference is not a loss until the team has decided what is an error.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The revenue assurance team reads the findings and decides what is an error. A named member of the team corrects a bill. Where the records show no cause, and where the comparison is not complete, the agent says so and the team looks. The agent decides nothing and corrects nothing.
