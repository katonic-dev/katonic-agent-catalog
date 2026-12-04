# Pump Price Change Check

For one price check, sets out each station's prices against the approved price file by the price rules PPR-1 to PPR-4 as the company's retail system measures them, so that the pricing analyst sees every station and grade whose pumps or price sign differ from the file, by how much and since when. It changes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The pricing analyst, after each price change takes effect |
| How people meet it | Work Room, Automations: the pricing analyst reads the result |
| Reads from | The company's retail system: the approved price file with its prices and the time it takes effect, each station's pump and price sign prices with the time each was set, and the system's measure of each, in one read |
| Changes | Saves a draft price check. No price was changed at any station. |

## What it does

- Reads the price check, every time, in one read: the price check as held and what the system worked out.
- Gives one row for each station on the file's prices.
- Gives one row for each grade whose pumps or price sign differ, with both prices, the difference and since when.
- Dates a price set before the file took effect from the time the file took effect, with the system's sentence that says so.
- Names a grade the file does not price as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: matches, differs, rules silent. It judges no rule again and works out no date or figure.
- Saves the price check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the pricing analyst, the price rules are silent; for the pricing analyst, station prices that differ from the file; for the pricing analyst, every station on the file's prices.

## What it does not do

- Change a price or send a price to a station.
- Change the price file.
- Say why a station's price differs.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the retail system's fields and sentences.
- The company's retail system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft pump price change check. For the pricing analyst. No price is changed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Pump Price Change Check".
- **The form.** One field, "Price check": the price check's id, for example PCK-2501.
- **What else starts it.** Nothing else: it is started by hand for one price check.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `PCK-2501`: every station on the file's prices. Proposal: for the pricing analyst, every station on the file's prices.
- `PCK-2502`: pumps and a price sign that differ from the file. Proposal: for the pricing analyst, station prices that differ from the file.
- `PCK-2503`: a grade the file does not price. Proposal: for the pricing analyst, the price rules are silent.
- `PCK-2599`: the system holds no such price check. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The pricing analyst decides what is corrected at each station, and what is done about a grade the file does not price. The agent decides nothing and changes nothing.
