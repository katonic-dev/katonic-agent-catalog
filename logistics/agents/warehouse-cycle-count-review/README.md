# Warehouse Cycle Count Review

When a cycle count of the distribution centre is closed, sets out each line's count against the book stock under the count rules WC-1 to WC-6: the recount where there is one, the variance both ways with its value, and the tolerance, and lists each line short or surplus over tolerance, each item not on the book and each line that cannot be compared, with the sentence of the operator's freight system. It prepares the review for the warehouse manager. It adjusts no book stock and writes nothing off.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A cycle count closed in the freight system, or the warehouse manager |
| How people meet it | A cycle count: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the cycle count as held (the site, the area, the day counted, who counted, and each line with its item, bin, unit, book quantity, quantity counted, any recount and unit value), and what the system worked out: for each line the variance both ways, its value and the tolerance, one measure for each line with its rule, a standing and a sentence, and the book value, the counted value and the net variance, in one read |
| Changes | Saves a draft cycle count review. No book stock was adjusted and nothing was written off. |

## What it does

- Reads the cycle count, every time. One read gives the count as held and what the system worked out: for each line the recount where there is one, the variance both ways, its value and the tolerance, each with a standing and a sentence, and the values over the lines compared.
- Writes a row for each line of the count, with the system's sentence and its standing as the mark. It works out no variance, no value and no tolerance.
- Marks a variance exactly at the tolerance, and a line a recount brings within it, as within tolerance, with the system's sentence.
- Names each line short or surplus over tolerance and each item not on the book in the summary.
- Where a line has no quantity counted, marks the row cannot tell.
- Saves the cycle count review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the warehouse manager.

## What it does not do

- Adjust the book stock, write off or write on a line, or order a recount.
- Name a cause of a variance or the person who caused it.
- Work out a variance, a value or a tolerance of its own, or mark a row by its own reading.
- Answer a question after the cycle count review. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Freight and fleet desk, which sends the cycle count, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every item, figure, standing and sentence the reply needs, and code writes the reply. A cycle count the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## The rules

The freight system holds the rules WC-1 to WC-6 and measures each case against them:

| Rule | What is checked |
|---|---|
| WC-1 | A line's variance is the quantity counted minus the book quantity, both ways, and its value is the variance times the unit value. |
| WC-2 | A line's tolerance is the higher of 1 unit and 2% of its book quantity. A variance exactly at the tolerance is within it. |
| WC-3 | Where a line was recounted, the recount stands in place of the first count. |
| WC-4 | A line short or over by more than its tolerance is a variance over tolerance, short or surplus. |
| WC-5 | An item counted that the book stock does not hold has no book quantity to compare: it is not on the book. |
| WC-6 | A line with no quantity counted cannot be compared: the records give no answer. |

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `CYC-7601`: Aisle B, four lines: garden hose reels counted as booked; patio heaters 49 against 50; outdoor lanterns 112 at the first count and 119 at the recount against 120; large plant pots 197 against 200. Proposal: every line within tolerance.
- `CYC-7602`: Aisle C: bathroom tiles 72 boxes against 80 booked; tile adhesive 149 against 150. Proposal: variances to investigate.
- `CYC-7603`: Aisle D: desk lamps 46 cartons against 40 booked; office chairs counted as booked. Proposal: variances to investigate.
- `CYC-7604`: Aisle E: cordless drills counted as booked; 12 cartons of drill bit sets counted, an item the book stock does not hold. Proposal: variances to investigate.
- `CYC-7605`: Aisle F: kitchen scales counted as booked; toasters with no quantity counted. Proposal: a count to complete first.
- `CYC-7699`: the system holds no such cycle count. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The warehouse manager decides what is investigated, has a line counted again and decides whether the book stock is adjusted. The agent decides nothing, names no cause and changes nothing.
