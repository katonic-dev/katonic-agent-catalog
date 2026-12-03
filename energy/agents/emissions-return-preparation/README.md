# Emissions Return Preparation

For one month of the Tolland Alpha installation, drafts the emissions return from the flaring, venting and fuel gas records as the company's hydrocarbons system measures them against the return rules ER-1 to ER-5, so that the environmental adviser has every figure with its source: flared, vented and fuel gas in thousand standard cubic metres and tonnes of CO2 equivalent, any day or event with no record, flaring against the consent's monthly limit, and a stream the rules give no factor. It files nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The environmental adviser, once a month's records are in |
| How people meet it | Work Room, Automations: the environmental adviser reads the result |
| Reads from | The company's hydrocarbons system: the month's flare meter readings, vent events, fuel gas total and other streams, and the system's measure of each figure, in one read |
| Changes | Saves a draft draft emissions return. The records are unchanged and nothing was filed with the regulator. |

## What it does

- Reads the month, every time, in one read: the records as held and what the system worked out.
- Gives one row for each stream with its figure, its tonnes and its source, and one for the flaring consent.
- Marks flaring of exactly the consent's limit as within it, with the system's sentence that says so.
- Names each day with no flare reading and each vent event with no volume.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: complete, gap, within limit, over limit, rules silent. It judges no rule again and works out no date or figure.
- Saves the draft emissions return as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the environmental adviser, the return rules are silent; for the environmental adviser, records missing before the return; for the environmental adviser, a flaring limit exceeded to report; for the environmental adviser, return ready to review.

## What it does not do

- File a return or send anything to the regulator.
- Estimate a missing reading or volume.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft emissions return. For the environmental adviser. Not filed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Emissions Return Preparation".
- **The form.** One field, "Period": the month, for example 2026-10 or October 2026.
- **What else starts it.** Nothing else: it is started by hand for one month.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `2026-10`: every record complete, flaring exactly on the consent's limit. Proposal: for the environmental adviser, return ready to review.
- `2026-09`: two days with no flare reading and a vent event with no volume. Proposal: for the environmental adviser, records missing before the return.
- `2026-08`: flaring over the consent's monthly limit. Proposal: for the environmental adviser, a flaring limit exceeded to report.
- `2026-07`: a stream the return rules give no factor. Proposal: for the environmental adviser, the return rules are silent.
- `2026-11`: the system holds no such period. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The environmental adviser decides whether the return is filed, how missing records are made good, how an exceedance of the flaring consent is reported, and how a stream the rules give no factor is reported. The agent decides nothing and changes nothing.
