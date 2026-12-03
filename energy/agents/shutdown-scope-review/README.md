# Shutdown Scope Review

For a planned shutdown of the company, checks each item of its work list against the shutdown scope rules SS-1 to SS-4 as the company's integrity system measures them, so that the shutdown manager can challenge the scope: items added after the scope froze without an approved scope change, items with no justification, a justification that does not stand (an inspection record that did not fail, a change that is not approved), and a category the rules do not cover. It removes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The shutdown manager, after the scope freezes and before the scope review meeting |
| How people meet it | Work Room, Automations: the shutdown manager reads the result |
| Reads from | The company's integrity system: the shutdown with its work list and scope changes, the assets' inspection records, the operations system's changes and the system's measure of each item, in one read |
| Changes | Saves a draft scope review. The work list is unchanged: no item was added, removed or approved. |

## What it does

- Reads the shutdown, every time, in one read: the shutdown as held and what the system worked out.
- Gives one row for each item of the work list.
- Marks an item added on the freeze date as not late, with the system's sentence that says so.
- Names a change that is not approved, read from the operations system inside the one read.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, late addition, no justification, query, rules silent. It judges no rule again and works out no date or figure.
- Saves the scope review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the shutdown manager, the scope rules are silent; for the shutdown manager, items to challenge; for the shutdown manager, scope in line with the rules.

## What it does not do

- Add, remove or approve an item, or approve a scope change.
- Say whether an item is needed.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the integrity system's fields and sentences.
- The company's integrity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft shutdown scope review. For the shutdown manager. Not approved.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Shutdown Scope Review".
- **The form.** One field, "Planned shutdown": the shutdown's id.
- **What else starts it.** Nothing else: it is started by hand for one planned shutdown.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `TAR-7101`: every item kept to the rules, one added on the freeze date. Proposal: for the shutdown manager, scope in line with the rules.
- `TAR-7102`: a late addition and an item with no justification. Proposal: for the shutdown manager, items to challenge.
- `TAR-7103`: a change that is not approved, and a late addition with an approved scope change. Proposal: for the shutdown manager, items to challenge.
- `TAR-7104`: an item of a category the rules do not cover. Proposal: for the shutdown manager, the scope rules are silent.
- `TAR-7199`: the system holds no such planned shutdown. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The shutdown manager decides what stays in the scope, challenges a late addition or an item with no justification, and decides on an item of a category the rules do not cover. The agent decides nothing and changes nothing.
