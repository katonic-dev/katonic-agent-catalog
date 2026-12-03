# Well and Equipment Integrity Check

For one well or piece of equipment of the Tolland Alpha installation, sets out each task of its integrity programme as the company's integrity system measures it against the integrity programme rules IP-1 to IP-4, so that the integrity engineer sees at once what is overdue, missing or failed: the last inspection or test of each task, its result, its due date, any approved deferral, and a task the programme gives no interval. It declares no asset fit for service and defers nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The integrity engineer, before a review of an asset or a campaign of inspections |
| How people meet it | Work Room, Automations: the integrity engineer reads the result |
| Reads from | The company's integrity system: the asset with its integrity programme, its inspection and test records and its deferrals, and the system's measure of each task, in one read |
| Changes | Saves a draft integrity check. The asset is unchanged: no task was deferred, closed or scheduled. |

## What it does

- Reads the asset, every time, in one read: the asset as held and what the system worked out.
- Gives one row for each task of the programme, with its last record, result and due date.
- Marks a task due on the day of the check as in date, with the system's sentence that says so.
- Names a failed result that stands, and a deferral with who approved it and its end date.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, overdue, missing, failed, deferred, rules silent. It judges no rule again and works out no date or figure.
- Saves the integrity check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the integrity engineer, the programme is silent; for the integrity engineer, failed items to assess; for the integrity engineer, overdue or missing items to schedule; for the integrity engineer, nothing overdue or failed.

## What it does not do

- Declare an asset fit or unfit for service, or write that it is safe.
- Defer, close or schedule a task.
- Judge how much a failed result or an overdue task matters.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the integrity system's fields and sentences.
- The company's integrity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft integrity check. For the integrity engineer. Not a statement of fitness for service.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Well and Equipment Integrity Check".
- **The form.** One field, "Asset": the asset's id, a well or a piece of equipment.
- **What else starts it.** Nothing else: it is started by hand for one asset.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `AST-2201`: every task in date, one due on the day of the check. Proposal: for the integrity engineer, nothing overdue or failed.
- `AST-2202`: an overdue annulus survey and a leak-off test with no record. Proposal: for the integrity engineer, overdue or missing items to schedule.
- `AST-2204`: a failed valve test that stands. Proposal: for the integrity engineer, failed items to assess.
- `AST-2207`: an internal inspection past its due date under an approved deferral. Proposal: for the integrity engineer, nothing overdue or failed.
- `AST-2206`: a task the programme gives no interval. Proposal: for the integrity engineer, the programme is silent.
- `AST-2299`: the system holds no such asset. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The integrity engineer decides what is done about each overdue, missing or failed item, whether a deferral stands, and how a task with no interval is to be measured. The agent decides nothing and changes nothing.
