# Free Zone Stock Reconciliation

For one month of the Northgate Free Zone Bonded Warehouse, sets out each stock line against the operator's stock rules FZ-1 to FZ-9, so that the free zone compliance officer starts from a complete picture: the opening balance, each into-bond and ex-bond movement with the declaration behind each exit to home use, each re-export with its proof of export, each recorded loss and whether it is approved, the expected closing balance the operator's customs system works out, the counted balance and the difference. One row for each stock line, a line with no movement included. It adjusts no stock, approves no loss and decides no duty.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The first working day of each month, for the month before, or a person starting it by hand for a month |
| How people meet it | Free zone stock: the Customs and trade desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customs system: the month from the count calendar with each line's counted balance, each stock line with its movements, declarations, proofs of export and losses, and the system's measure of each line, in one read |
| Changes | Saves a draft reconciliation. The draft adjusts no stock, approves no loss and decides no duty |

## What it does

- Reads the month, every time. One read gives the month's dates from the count calendar and the counted balances, and what the system worked out: whether the count is taken, where the opening balances come from, and for each stock line its depositor, goods and unit, the opening balance, each movement with its id, kind, quantity and date, the declaration or proof of export held or not, each recorded loss with its approval, the expected closing balance, the difference written out, and a standing and a sentence for each line.
- Writes one row for each stock line, a line with no movement included, with the system's sentence and rule, the difference as the system writes it, and the system's standing as the mark: reconciles, within tolerance, difference, not proved, not supported or rules silent. It judges no line again and works out no balance.
- Writes the difference as "none", "5 short, 0.50 per cent" or "3 over" with its per cent, as the system does, never with a minus sign.
- Marks a difference exactly on the tolerance as within tolerance, with the system's sentence.
- Takes out an approved loss, which raises nothing. Names an unapproved loss on its line with the reason the loss record gives, and names no fault.
- Where a re-export holds no proof of export, marks the line not proved and leaves whether duty is due to the free zone compliance officer.
- Where a movement is of a kind the rules do not list, says the expected closing balance cannot be told.
- For a month whose count is not yet taken, gives the system's sentence on when it is due, and saves nothing. For a month before the stock records start, gives the system's sentence, and saves nothing.
- Saves the reconciliation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the stock reconciles; differences to explain; or the rules do not cover a movement.

## What it does not do

- Adjust a balance, record a movement, or approve or write off a loss.
- Decide whether duty is due.
- Work out a balance, a difference or a percentage of its own, or mark a line by its own reading.
- Judge a person, or name a cause or a fault the records do not show.
- Answer a question after the reconciliation. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's customs system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The month read already gives every movement, declaration, proof of export and loss of the month, so the workflow reads no movement apart. The read of one movement serves the desk's look-up of one movement, and no step of the workflow calls it.
- The Customs and trade desk, which sends the month, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the customs system's read gives every stock line, balance, difference, standing and sentence the reply needs, and code writes the reply. A month the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `November 2026`, 31 Oct 2026 to the count on 27 Nov 2026. L01 reconciles. L02 reconciles, with an approved loss of 12 taken out. L03 is not proved: the re-export `FZM-6306` of 600 holds no proof of export. L04 is 5 short, 0.50 per cent, exactly on the tolerance: within tolerance. L05 is 18 short, 2.14 per cent, with the unapproved loss `FZM-6309`, "cartons crushed in racking", not taken out. L06 has no movement and reconciles. Proposal: differences to explain.
- `October 2026`: six lines, every one reconciles. Proposal: the stock reconciles.
- `September 2026`: L02 holds a repack, a kind the rules do not list, so its expected closing balance cannot be told. Proposal: the rules do not cover a movement.
- `December 2026`: the count is due on 24 Dec 2026 and not taken. The run stops before the save with the system's sentence, and nothing is saved.
- `August 2026`: the warehouse's stock records start on 1 Sep 2026. The run stops at the read with the system's own words, and nothing is saved.
- "Show free zone movement FZM-6399": a question on one movement is not the workflow's job; the run stops before any read.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The free zone compliance officer explains or reports each difference, approves a recorded loss, adjusts the stock and decides whether duty is due. The agent decides nothing, judges no one and changes nothing.
