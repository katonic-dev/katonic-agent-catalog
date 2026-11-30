# Expense Claim Review

Reviews an expense claim when it is submitted, one row for each line and each check, so that the expenses team lead starts from a complete picture: the expense policy limit for the claimant's grade, the receipt held, the daily meal limit, mileage at the policy rate, the days from the expense to the claim, the approver against the register and the approval matrix, and a split claim, each with the sentence of the company's payables system. An approver who is the claimant or not the claimant's manager, and a split claim, are named as control points in rows of their own, as the records that hold them, accusing no one. It approves nothing, pays nothing and changes no line.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An expense claim being submitted, or the claim handed to the desk |
| How people meet it | An expense claim: the Payables desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payables system: the claim with its lines, receipts and any company card line, the claimant from the register, the meals of each day, the claim total, the approver's limit, the other claims of the same day and the system's measure of each line and check, in one read |
| Changes | Saves a draft expense claim review. The draft approves nothing and leaves the claim as it was |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the claim, every time. One read gives the claim as held (the claimant, the time submitted, the approver named, each line with its receipt) and what the system worked out: the claimant's grade and manager, the meals of each day against the daily limit, the claim total, the approver's limit, the other claims of the same day with the totals together, and a standing and a sentence for each line, each day with meals, the approver and the split check.
- Writes one row for each line and check the system measures, with the system's sentence and its standing as the mark: within policy, over the limit, receipt missing, late, met, not met, nothing found, control point, disagree or rules silent. It judges no row again and works out no meal total, mileage amount or count of days.
- Marks an amount exactly on its limit, a line of exactly USD 25.00 with its receipt, and a line submitted on the 60th day as within policy, with the system's sentence.
- Where the receipt and a company card line give a different amount, shows both and chooses neither.
- Where the policy holds nothing for a category, marks the line rules silent.
- Names an approver who is the claimant or not the manager, and a split claim, each in a row of its own, marked control point, with the records that hold it, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: within policy; back to the claimant for receipts or corrections; a control point first; the records disagree; or the policy does not cover it.

## What it does not do

- Approve, countersign, reject, pay or change a claim or a line.
- Write to a claimant, or ask for a receipt.
- Work out a meal total, a mileage amount, an amount over a limit or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted on purpose, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the expenses team lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the claimant from the register, the approver's limit and the other claims of the same day, so the agent reads neither the register nor the policy apart.
- The Payables desk, which sends the claim's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_expense_claim_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft expense claim review. For the expenses team lead. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Line or check cell is never a dash) with one row for each line and check, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Expense Claim Review (automation)".
- **The form.** One field, "Expense claim": the claim's id.
- **What a run does.** One work step hands the agent the message "Review expense claim" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a claim is submitted, the arrival `expense-claim` calls the workflow's webhook with the claim's id. On the invented company, `POST /admin/simulate/expense-claim` makes one arrive, numbered from `EXP-7570`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `EXP-7501`: a hotel night exactly on the USD 200.00 limit and a taxi of exactly USD 25.00 with its receipt, both within policy. Proposal: within policy.
- `EXP-7502`: mileage USD 10.60 above the rate, a hotel night and a day's meals over the limit, and a parking line with no receipt. Proposal: back to the claimant for receipts or corrections.
- `EXP-7503`: the claimant named as the claim's approver, and two claims of the same day that together come to USD 1,940.00: two control points. Proposal: a control point first.
- `EXP-7504`: the hotel's receipt gives USD 190.00, the company card line USD 214.00: disagree. Proposal: the records disagree.
- `EXP-7505`: a desk chair, a category the policy does not hold, and internet exactly on its limit submitted on the 60th day. Proposal: the policy does not cover it.
- `EXP-7513`: the second claim of the split, read alone: its approver met, the same split control point. Proposal: a control point first.
- `EXP-7599`: the system holds no such claim. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The claimant's manager approves a claim. The expenses team lead decides on the review and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
