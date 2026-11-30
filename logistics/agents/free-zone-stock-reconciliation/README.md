# Free Zone Stock Reconciliation

For one month of the Northgate Free Zone Bonded Warehouse, sets out each stock line against the operator's stock rules FZ-1 to FZ-9, so that the free zone compliance officer starts from a complete picture: the opening balance, each into-bond and ex-bond movement with the declaration behind each exit to home use, each re-export with its proof of export, each recorded loss and whether it is approved, the expected closing balance the operator's customs system works out, the counted balance and the difference. One row for each stock line, a line with no movement included. It adjusts no stock, approves no loss and decides no duty.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The first working day of each month, for the month before, or a person starting it by hand for a month |
| How people meet it | Free zone stock: the Customs and trade desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customs system: the month from the count calendar with each line's counted balance, each stock line with its movements, declarations, proofs of export and losses, and the system's measure of each line, in one read; and one movement by its id when asked about it |
| Changes | Saves a draft reconciliation. The draft adjusts no stock, approves no loss and decides no duty |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the month, every time. One read gives the month's dates from the count calendar and the counted balances, and what the system worked out: whether the count is taken, where the opening balances come from, and for each stock line its depositor, goods and unit, the opening balance, each movement with its id, kind, quantity and date, the declaration or proof of export held or not, each recorded loss with its approval, the expected closing balance, the difference written out, and a standing and a sentence for each line.
- Writes one row for each stock line, a line with no movement included, with the system's sentence and rule, the difference as the system writes it, and the system's standing as the mark: reconciles, within tolerance, difference, not proved, not supported or rules silent. It judges no line again and works out no balance.
- Writes the difference as "none", "5 short, 0.50 per cent" or "3 over" with its per cent, as the system does, never with a minus sign.
- Marks a difference exactly on the tolerance as within tolerance, with the system's sentence.
- Takes out an approved loss, which raises nothing. Names an unapproved loss on its line with the reason the loss record gives, and names no fault.
- Where a re-export holds no proof of export, marks the line not proved and leaves whether duty is due to the free zone compliance officer.
- Where a movement is of a kind the rules do not list, says the expected closing balance cannot be told.
- For a month whose count is not yet taken, gives the system's sentence on when it is due, and saves nothing. For a month before the stock records start, gives the system's sentence, and saves nothing.
- Answers a question about one movement with the system's sentence for it, its line and its month.
- Saves the reconciliation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the stock reconciles; differences to explain; or the rules do not cover a movement.

## What it does not do

- Adjust a balance, record a movement, or approve or write off a loss.
- Decide whether duty is due.
- Work out a balance, a difference or a percentage of its own, or mark a line by its own reading.
- Judge a person, or name a cause or a fault the records do not show.
- Guarantee the same words on every run. The reconciliation is a draft for the free zone compliance officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's customs system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The month read already gives every movement, declaration, proof of export and loss of the month, so the agent reads movements apart only when asked about one.
- The Customs and trade desk, which sends the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_stock_reconciliation` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft free zone stock reconciliation. For the free zone compliance officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; one row for each stock line), and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Free Zone Stock Reconciliation (automation)".
- **The form.** One field, "Month": the month by its name and year, such as November 2026.
- **What a run does.** One work step hands the agent the message "Reconcile free zone stock for" with that month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, on the first working day of each month, for the month before. The operator has no arrival for a month's count. Not yet known: whether the platform's schedule can put the month before in the field. The customs system's month read takes only a named month, and a change that lets it read the month before is asked for.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each month test, the draft the operator holds after each, what the clock can put in the field, and one real start by the clock.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `November 2026`, 31 Oct 2026 to the count on 27 Nov 2026. L01 reconciles. L02 reconciles, with an approved loss of 12 taken out. L03 is not proved: the re-export `FZM-6306` of 600 holds no proof of export. L04 is 5 short, 0.50 per cent, exactly on the tolerance: within tolerance. L05 is 18 short, 2.14 per cent, with the unapproved loss `FZM-6309`, "cartons crushed in racking", not taken out. L06 has no movement and reconciles. Proposal: differences to explain.
- `October 2026`: six lines, every one reconciles. Proposal: the stock reconciles.
- `September 2026`: L02 holds a repack, a kind the rules do not list, so its expected closing balance cannot be told. Proposal: the rules do not cover a movement.
- `December 2026`: the count is due on 24 Dec 2026 and not taken. Two sentences, and nothing is saved.
- `August 2026`: the warehouse's stock records start on 1 Sep 2026. Two sentences, and nothing is saved.
- "Show free zone movement FZM-6399": the system holds no such movement.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The free zone compliance officer explains or reports each difference, approves a recorded loss, adjusts the stock and decides whether duty is due. The agent decides nothing, judges no one and changes nothing.
