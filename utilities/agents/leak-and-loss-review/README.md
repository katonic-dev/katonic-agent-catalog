# Leak and Loss Review

For one month's water balance, sets out for each district metered area what its district meter recorded against the volume billed and the unbilled use authorised, so that the network loss manager sees at once which districts lose water the records cannot explain: the unexplained loss and its share of the inflow, as the utility's network system works them out, and the one loss rule that applies. It raises no leak job and changes no bill.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A month's water balance being closed, or a member of the network loss team |
| How people meet it | Work Room, Automations, or a call from the network system |
| Reads from | The utility's network system: the month's balance with each district measured, in one read |
| Changes | Saves a draft loss review. The draft raises no leak job and leaves the balance as it was |

## What it does

- Takes the month in any form the platform sends it: Oct 2026, October 2026 or 2026-10, bare, in a sentence or in the form.
- Reads the balance, every time. One read gives each district as the balance was closed (its district meter, the days recorded, estimated or missing, the inflow, the volume billed and the unbilled use) and the system's measures with a sentence: the allowance for meter under-registration, the unexplained loss and its share of the inflow, and the one loss rule that applies.
- Writes one row for each district, in the order of the balance. The mark is the system's standing: within allowance, unexplained loss, meter to check or cannot be told.
- Lists the districts to follow up: a loss of more than 15.0% of the inflow, or use that comes to more than the inflow, where the meter or the billing is to be checked.
- Where a district meter's data is missing on more than three days, works out no loss and names the district as the record to settle first.
- Saves the review as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Raise a leak job, send a crew, or change a bill, a meter reading or the balance.
- Say where a leak is, or choose between a faulty meter and a billing fault.
- Work out a volume, an allowance or a loss of its own.

## What you set up

- No model: the workflow has no model step.
- The utility's network system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `Aug 2026`: every district within allowance; DMA-2105 at exactly 15.0% is within allowance, and DMA-2103 with 2 days estimated is measured as any other. Proposal: no district to follow up.
- `Sep 2026`: DMA-2102 has an unexplained loss of 7,824 m3, 32.5% of the inflow, under LL-2. Proposal: districts to follow up.
- `Oct 2026`: DMA-2101's use comes to 2,858 m3 more than its inflow, so its meter or its billing is to be checked under LL-3. Proposal: districts to follow up.
- `Jul 2026`: FM-2104 recorded on 25 of 31 days, so the inflow of DMA-2104 cannot be told under LL-4. Proposal: a record to settle first.
- `Mar 2026`: the system holds no balance for it. The run ends at its read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The network loss manager decides which district is followed up, raises any leak job, and has a district meter's missing data settled. The agent decides nothing and changes nothing.
