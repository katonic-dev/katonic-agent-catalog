# Joint Venture Billing Check

For a joint interest billing received from Corrow Petroleum, the operator of the Harl North joint venture, checks each charge against the operating agreement and the approved budgets, the billing rules JV-1 to JV-4, as the company's hydrocarbons system measures them, so that the joint venture accountant sees what to query: a category that is not chargeable or not named, a line over what is left of its budget, an overhead at another rate and a share billed that differs. It pays nothing and disputes nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A joint interest billing received from the operator, or handed to the joint venture accounting desk |
| How people meet it | Work Room, Automations: the joint venture accountant reads the result |
| Reads from | The company's hydrocarbons system: the billing with its lines, the operating agreement, the approved budgets and what was billed against them before, and the system's measure of each charge, in one read |
| Changes | Saves a draft billing check. The billing is unchanged: nothing was paid, accepted or disputed. |

## What it does

- Reads the billing, every time, in one read: the billing as held and what the system worked out.
- Gives one row for each line, one for the overhead and one for the company's share.
- Marks a line exactly equal to what is left of its budget as fitting, with the system's sentence that says so.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, query, not met, rules silent. It judges no rule again and works out no date or figure.
- Saves the billing check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the joint venture accountant, the operating agreement is silent; for the joint venture accountant, charges to query with the operator; for the joint venture accountant, nothing to query.

## What it does not do

- Pay, accept, dispute or short-pay a billing.
- Write to the operator.
- Say how much should be paid.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft joint interest billing check. For the joint venture accountant. Not paid or disputed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Joint Venture Billing Check".
- **The form.** One field, "Joint interest billing": the billing's id.
- **What else starts it.** A call. The accounts payable system calls the workflow with the billing's id when a joint interest billing is received.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `JIB-5101`: every charge in line, one line exactly what is left of its budget. Proposal: for the joint venture accountant, nothing to query.
- `JIB-5102`: a charge that is not chargeable, an overhead at another rate and a share that differs. Proposal: for the joint venture accountant, charges to query with the operator.
- `JIB-5103`: a line over what is left of its budget and an overhead at another rate. Proposal: for the joint venture accountant, charges to query with the operator.
- `JIB-5104`: a category the operating agreement does not name. Proposal: for the joint venture accountant, the operating agreement is silent.
- `JIB-5199`: the system holds no such joint interest billing. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The joint venture accountant decides what is paid, what is queried with the operator and how a category the agreement does not name is treated. The agent decides nothing and changes nothing.
