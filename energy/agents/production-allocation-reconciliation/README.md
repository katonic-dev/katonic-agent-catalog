# Production Allocation Reconciliation

For one closed month of the Tolland Deep field, sets out the metered production against the allocation to wells and partners as the company's hydrocarbons system measures it against the allocation rules HA-1 to HA-4, so that the hydrocarbon accountant sees every difference over tolerance: the wells' sum against the fiscal export meter, each well against its share from its well test, each partner against its equity share, and a well with no valid well test. It corrects nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The hydrocarbon accountant, once a month is closed |
| How people meet it | Work Room, Automations: the hydrocarbon accountant reads the result |
| Reads from | The company's hydrocarbons system: the month's fiscal meter total, well tests and allocation statement, the partners' equity, and the system's measure of each difference, in one read |
| Changes | Saves a draft allocation reconciliation. The allocation is unchanged: no month was closed or reopened and no statement was corrected. |

## What it does

- Reads the month, every time, in one read: the allocation as held and what the system worked out.
- Gives one row for the meter, one for each well and one for each partner, each with its difference in barrels and percent.
- Marks a well's difference of exactly 1.0% as within tolerance, with the system's sentence that says so.
- Names a well with no valid well test as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: within tolerance, over tolerance, rules silent. It judges no rule again and works out no date or figure.
- Saves the allocation reconciliation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the hydrocarbon accountant, the allocation rules are silent; for the hydrocarbon accountant, differences over tolerance to investigate; for the hydrocarbon accountant, within tolerance.

## What it does not do

- Correct, close or reopen an allocation.
- Say which figure is right.
- Send anything to a partner.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft allocation reconciliation. For the hydrocarbon accountant. The month is not reopened.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Production Allocation Reconciliation".
- **The form.** One field, "Period": the month, for example 2026-10 or October 2026.
- **What else starts it.** Nothing else: it is started by hand for one month.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `2026-10`: every difference within tolerance, three wells exactly on 1.0%. Proposal: for the hydrocarbon accountant, within tolerance.
- `2026-09`: two wells and two partners over tolerance. Proposal: for the hydrocarbon accountant, differences over tolerance to investigate.
- `2026-08`: the wells' sum short of the fiscal meter. Proposal: for the hydrocarbon accountant, differences over tolerance to investigate.
- `2026-07`: a well with no valid well test. Proposal: for the hydrocarbon accountant, the allocation rules are silent.
- `2026-11`: the system holds no such period. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The hydrocarbon accountant decides what is done about each difference over tolerance, whether a statement is corrected, and how a well with no valid well test is allocated. The agent decides nothing and changes nothing.
