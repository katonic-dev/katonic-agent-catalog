# Fuel Retail Site Reconciliation

For one service station's week, sets out its wet stock reconciliation against the wet stock rules WS-1 to WS-4 as the company's retail system measures them, so that the area manager sees what to look into: a tank whose closing dip differs from its book stock by more than 0.5% of the week's pump sales, a dip missing, a delivery that does not match the depot's dispatch note, and a product the tolerance does not cover. It writes off nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A site's week closed in the retail back office, or handed to the area manager |
| How people meet it | Work Room, Automations: the area manager reads the result |
| Reads from | The company's retail system: the site's week with each tank's dips and pump sales and each delivery, the depot's dispatch notes, and the system's measure of each, in one read |
| Changes | Saves a draft site reconciliation. The reconciliation is unchanged: no loss was written off and no stock was adjusted. |

## What it does

- Reads the site's week, every time, in one read: the week as held and what the system worked out.
- Gives one row for each tank and one for each delivery.
- Marks a difference of exactly 0.5% of the week's pump sales as within tolerance, with the system's sentence that says so.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: within tolerance, outside tolerance, missing, matched, query, rules silent. It judges no rule again and works out no date or figure.
- Saves the site reconciliation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the area manager, the wet stock rules are silent; for the area manager, points to look into; for the area manager, ready to review.

## What it does not do

- Write off a loss or adjust stock.
- Raise a claim with a haulier.
- Say that anyone took fuel.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the retail system's fields and sentences.
- The company's retail system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft site reconciliation. For the area manager. Nothing written off.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Fuel Retail Site Reconciliation".
- **The form.** One field, "Site reconciliation": the reconciliation's id.
- **What else starts it.** A call. The retail back office calls the workflow with the reconciliation's id when a site's week is closed.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `FRS-8101`: every tank within tolerance, one exactly on it, and every delivery matched. Proposal: for the area manager, ready to review.
- `FRS-8102`: a closing dip missing. Proposal: for the area manager, points to look into.
- `FRS-8103`: a tank outside tolerance and a delivery the depot has no dispatch note for. Proposal: for the area manager, points to look into.
- `FRS-8104`: a product the tolerance does not cover. Proposal: for the area manager, the wet stock rules are silent.
- `FRS-8199`: the system holds no such site reconciliation. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The area manager decides what is looked into at the site, whether any loss is written off, and how a product the tolerance does not cover is treated. The agent decides nothing and changes nothing.
