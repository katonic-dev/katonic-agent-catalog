# Maverick Buyer Report

For one month that has ended, reads the card and other spend outside a purchase order across every cost centre, groups the lines outside the agreed routes by cost centre, supplier and category, and lists the repeat buying, so that the procurement lead sees where buying keeps going round the routes: three or more lines of one group, off contract while a contracted supplier was available, or with no contract, each with the company procurement system's sentence. It names the records only. It blocks no card and writes to no cost centre, employee or supplier.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the sixth working day of each month, for the month before, or the procurement lead for one closed month |
| How people meet it | Work Room, Automations, where staff start it with the month |
| Reads from | The company's procurement system: every spend line outside a purchase order in the month, with the contracts desk's measure of each line's route and the system's measure of each group, in one read |
| Changes | Saves a draft maverick buyer report. The draft blocks no card |

## What it does

- Reads the month, every time. One read gives every spend line outside a purchase order with its cost centre, supplier, category, amount and how it was bought, and what the system worked out: one row for each group of lines outside the agreed routes and the company's month, each with a standing and a sentence. A line on contract follows the agreed route and is in no group.
- Writes one row for each group, with the system's sentence and its standing as the mark: repeat off contract, repeat no contract, once or twice or cannot tell; then the company's month: within, follow up or cannot tell.
- Treats a group of exactly two lines as once or twice, not repeat buying, with the system's sentence.
- Marks a group cannot tell where the contract's record and its signed text give a line two ways, or a line bills two categories, and chooses no way.
- Names a card by its holder, never by its number, and accuses no one.
- Saves the report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no repeat buying outside the agreed routes; repeat buying with no contract to source; repeat buying off contract to follow up; or the records cannot tell.

## What it does not do

- Block, cancel or change a purchasing card.
- Write to a cost centre, an employee or a supplier.
- Work out a total, a count or a share of its own.
- Call a person a maverick buyer, name a motive or say that anyone acted wrongly.

## What you set up

- No model: the workflow has no model step.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A month that has not ended ends the run at its read step, and a month with no spend line at the check, each with the system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Maverick Buyer Report".
- **The form.** One field, "Month (name and year)".
- **What else starts it.** A clock on the sixth working day of each month, for the month before. With the company's date pinned at 30 Nov 2026 the next clock day does not come, so the cases are run by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- August 2026: one group outside the routes, two office supplies lines on a card, not repeat buying. Proposal: no repeat buying outside the agreed routes.
- June 2026: three card lines from Coldharbour Lift Trucks while CTR-8601's Saltby Industrial Gases was available. Proposal: repeat buying off contract to follow up.
- July 2026: three invoices from Axholme Lifting Gear, a category no contract covers. Proposal: repeat buying with no contract to source.
- October 2026: two groups the records give two ways or that bill two categories, beside two repeat groups. Proposal: the records cannot tell.
- November 2026, a month not ended, and May 2026, a month with no spend line: the system's sentence, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The procurement lead decides any follow-up with a cost centre and settles a group the records give two ways. The agent decides nothing, accuses no one and changes nothing.
