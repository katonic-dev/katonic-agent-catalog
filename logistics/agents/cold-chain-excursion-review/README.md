# Cold Chain Excursion Review

When a reefer shipment is delivered, reads its temperature log against the product's limit under the cold chain rules CC-1 to CC-6 and lists each excursion: when it started and ended, how long it lasted and the highest or lowest reading, against the allowance of 30 minutes, with each gap in the log, each with the sentence of the operator's freight system. It prepares the review for the quality manager. It releases, holds, rejects or destroys no goods and tells the customer nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A reefer shipment delivered and its temperature log closed, or the quality manager |
| How people meet it | A reefer shipment: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the reefer shipment as held (the customer, the container, the product, the product sheet's limit and the reefer unit's log, a reading every 15 minutes), and what the system worked out: each run of readings outside the limit timed from the first reading outside to the first back within, each gap of more than 30 minutes, one measure for the log and for each run and gap with its rule, a standing and a sentence, and the count of readings outside the limit, in one read |
| Changes | Saves a draft cold chain excursion review. No goods were released, held, rejected or destroyed, and the customer was told nothing. |

## What it does

- Reads the reefer shipment, every time. One read gives the product, its limit and the reefer unit's log, and what the system worked out: each run outside the limit with its times, minutes and highest or lowest reading, each gap, each with a standing and a sentence.
- Writes a row for the log, a row for each run outside the limit and a row for each gap, with the system's sentence and its standing as the mark. It times no run and finds no gap of its own.
- Marks a reading exactly on a limit as within it and a run of exactly 30 minutes as a brief excursion, with the system's sentence.
- Names each excursion beyond the allowance, above or below the limit, in the summary.
- Where the log has a gap, marks it cannot tell; where the product has no limit, marks the log rules silent.
- Saves the cold chain excursion review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the quality manager.

## What it does not do

- Release, hold, reject or destroy goods, or raise a claim.
- Tell the customer or the carrier anything, or name a cause of an excursion.
- Time a run, find a gap or mark a row by its own reading.
- Answer a question after the cold chain excursion review. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Freight and fleet desk, which sends the reefer shipment, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every item, figure, standing and sentence the reply needs, and code writes the reply. A reefer shipment the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## The rules

The freight system holds the rules CC-1 to CC-6 and measures each case against them:

| Rule | What is checked |
|---|---|
| CC-1 | The product's limit is the range on its product sheet. A reading exactly on a limit is within it. |
| CC-2 | An excursion is a run of readings outside the limit, timed from the first reading outside to the first reading back within, or to the last reading where none comes back. |
| CC-3 | An excursion of 30 minutes or less is within the product's allowance: a brief excursion, recorded. |
| CC-4 | An excursion of more than 30 minutes is beyond the allowance. |
| CC-5 | Where two readings are more than 30 minutes apart, the temperature between them cannot be told. |
| CC-6 | A product whose sheet holds no limit: the rules hold nothing for it. |

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `RFS-7701`: Vaccines for animal health, limit 2.0 to 8.0 °C; one reading of 8.0 °C and one of 2.0 °C, every other between. Proposal: no excursion beyond the allowance.
- `RFS-7702`: Dairy desserts, limit 2.0 to 8.0 °C; five readings from 23:00 above the limit, highest 10.8 °C, back within at 00:15. Proposal: excursions to assess.
- `RFS-7703`: Fresh fish, limit 0.0 to 4.0 °C; two readings above from 21:30, back within at 22:00; three below from 03:00, lowest -1.5 °C, back within at 03:45. Proposal: excursions to assess.
- `RFS-7704`: Insulin pens, limit 2.0 to 8.0 °C; no reading from 22:45 to 00:00; every reading held within the limit. Proposal: a log or a limit to complete first.
- `RFS-7705`: Cut flowers, mixed, whose product sheet holds no limit. Proposal: a log or a limit to complete first.
- `RFS-7799`: the system holds no such reefer shipment. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The quality manager decides whether the goods are released, held or rejected, asks for a missing part of the log or a product's limit, and tells the customer. The agent decides nothing, names no cause and changes nothing.
