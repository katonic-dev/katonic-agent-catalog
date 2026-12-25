# Management of Change Review

For a change to plant or a procedure raised on the Tolland Alpha installation, checks the change against the management of change procedure MC-1 to MC-6, one row for each rule as the company's operations system measures it, so that the change authority decides from a complete picture: the risk class, each review and approval that class needs, how long a temporary change runs, the documents to update and the pre-start-up review of a change in use. It lists the missing reviews and approvals and approves nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A change being raised on the operations system, or handed to the operations desk |
| How people meet it | Work Room, Automations: the change authority reads the result |
| Reads from | The company's operations system: the change with its reviews, approvals and documents, the people who recorded them and the system's measure of each rule, in one read |
| Changes | Saves a draft change review. The change is unchanged: nothing was approved, rejected or put into use. |

## What it does

- Reads the change, every time, in one read: the change as held and what the system worked out.
- Gives one row for each review and approval the risk class needs, recorded with who and when, or missing.
- Marks a temporary change of exactly 90 days as met, with the system's sentence that says so.
- Names a change in use with no pre-start-up review.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, complete, missing, not met, does not apply, rules silent. It judges no rule again and works out no date or figure.
- Saves the change review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the change authority, the procedure is silent; for the change authority, items missing before decision; for the change authority, ready for decision.

## What it does not do

- Approve, reject or put a change into use, or change it.
- Give a change a risk class of its own.
- Write that a change is safe.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft management of change review. For the change authority. Not approved.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Management of Change Review".
- **The form.** One field, "Change request": the change's id.
- **What else starts it.** A webhook. When a change is raised, the arrival `change-raised` calls the workflow's webhook with the change's id. On the simulated company, `POST /admin/simulate/change-raised` makes one arrive, numbered from `MOC-3170`: the medium risk clamp of the first template and the high risk injection point of the second both arrive with no review and no approval recorded, so both read "for the change authority, items missing before decision".
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `MOC-3101`: a medium risk temporary change with every review and approval recorded, exactly 90 days long. Proposal: for the change authority, ready for decision.
- `MOC-3102`: a high risk change without its HAZOP and the technical authority's approval. Proposal: for the change authority, items missing before decision.
- `MOC-3103`: a temporary change longer than 90 days. Proposal: for the change authority, items missing before decision.
- `MOC-3104`: a change in use with no pre-start-up review. Proposal: for the change authority, items missing before decision.
- `MOC-3105`: a change with no risk class recorded. Proposal: for the change authority, the procedure is silent.
- `MOC-3199`: the system holds no such change request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The change authority decides whether a change is approved, sends it back to its owner for what is missing, and gives a change its risk class where none is recorded. The agent decides nothing and changes nothing.
