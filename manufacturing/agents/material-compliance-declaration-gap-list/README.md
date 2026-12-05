# Material Compliance Declaration Gap List

Each week, sets out from the records of the company's QMS each finished item of one compliance scope with the components of its released bill of materials whose substance declaration is missing, expired, failing or incomplete against the restricted substance list, against the rules MC-1 to MC-5. So the quality manager sees the declaration gaps in one list. It writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The weekly clock, once for each compliance scope, or a quality manager starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the scope as held, and the system's row for each finished item, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft declaration gap list. The draft writes to no supplier |

## What it does

- Reads the compliance scope, every time. One read gives the scope as held and what the QMS worked out for the company date: a row for each finished item, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each finished item, with the system's sentence and its standing as the mark.
- Lists each component whose declaration is failing, expired, missing or incomplete, with its declaration.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: declarations failing, expired or missing to follow up; cannot tell, declarations incomplete; or every finished item declared.

## What it does not do

- Write to a supplier.
- Hold a shipment.
- Change a bill of materials or a declaration.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft declaration gap list. For the quality manager. Nothing sent to a supplier.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Material Compliance Declaration Gap List".
- **The form.** One field, "Compliance scope": the compliance scope's id.
- **What else starts it.** A clock. Each Monday at 06:30 the clock starts one run for each compliance scope, with the scope's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `MCG-9001`: the CP-40's seal declaration ran out ten days ago and the CP-65 impeller has no declaration at all. Proposal: finished items with a declaration failing, expired or missing to follow up.
- `MCG-9002`: the valve's stem seal ring reports cadmium over the limit, and its handwheel declaration leaves one substance out. Proposal: finished items with a declaration failing, expired or missing to follow up.
- `MCG-9003`: the housing casting's declaration leaves one substance out, and the drive shaft is fully declared. Proposal: cannot tell: declarations incomplete.
- `MCG-9099`: the system holds no such compliance scope. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The quality manager decides what to follow up. The agent decides nothing and changes nothing.
