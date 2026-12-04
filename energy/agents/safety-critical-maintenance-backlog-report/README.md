# Safety-Critical Maintenance Backlog Report

For the backlog report of one installation at the end of a week, sets out the open maintenance work orders on safety-critical elements against the backlog rules BKL-1 to BKL-4 as the company's integrity system measures them, so that the maintenance manager sees the hours open, overdue and deferred in each element group, every work order past its due date, every deferral that has lapsed and every work order with no element group. It defers nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The maintenance planner, at the end of each week |
| How people meet it | Work Room, Automations: the maintenance manager reads the result |
| Reads from | The company's integrity system: the installation's maintenance work orders with their element groups, hours, due dates and deferrals, and the system's measure of each element group, in one read |
| Changes | Saves a draft backlog report. No work order was completed, deferred or planned. |

## What it does

- Reads the backlog report, every time, in one read: the backlog report as held and what the system worked out.
- Gives one row for each element group, with its open, overdue and deferred hours.
- Names each work order overdue, and each deferral whose new date has passed.
- Marks a work order due on the last day of the week as not overdue, with the system's sentence that says so.
- Names a work order on a safety-critical element with no element group as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: within plan, deferred, overdue, rules silent. It judges no rule again and works out no date or figure.
- Saves the backlog report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the maintenance manager, the backlog rules are silent; for the maintenance manager, overdue safety-critical work to respond to; for the maintenance manager, no safety-critical work overdue.

## What it does not do

- Complete, defer or plan a work order.
- Change a due date, an estimate or a deferral.
- Say that overdue safety-critical work is acceptable.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the integrity system's fields and sentences.
- The company's integrity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft safety-critical maintenance backlog report. For the maintenance manager. No work order is deferred.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Safety-Critical Maintenance Backlog Report".
- **The form.** One field, "Backlog report": the backlog report's id, for example SBL-1401.
- **What else starts it.** Nothing else: it is started by hand for one backlog report.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `SBL-1401`: work overdue, a deferral that has lapsed and work deferred. Proposal: for the maintenance manager, overdue safety-critical work to respond to.
- `SBL-1402`: work deferred and a work order due on the last day of the week. Proposal: for the maintenance manager, no safety-critical work overdue.
- `SBL-1403`: every element group within plan. Proposal: for the maintenance manager, no safety-critical work overdue.
- `SBL-1404`: a work order with no element group. Proposal: for the maintenance manager, the backlog rules are silent.
- `SBL-1499`: the system holds no such backlog report. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance manager decides the response to the backlog, and what is done about a work order with no element group. The agent decides nothing and changes nothing.
