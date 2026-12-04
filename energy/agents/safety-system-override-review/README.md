# Safety System Override Review

For the override and inhibit register of one area of the Tolland Alpha installation, sets out each override, inhibit and bypass of a safety system against the override rules SBR-1 to SBR-5 as the company's operations system measures them, so that the area authority sees every override that is unauthorised, has no risk assessment or compensating measure, or is past its expiry date, and every override on a system the rules do not cover. It removes nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The area authority, at the start of each shift and before the weekly safety meeting |
| How people meet it | Work Room, Automations: the area authority reads the result |
| Reads from | The company's operations system: the area's register with each override's authorisation, risk assessment, measures and expiry date, the people's competences, and the system's measure of each override, in one read |
| Changes | Saves a draft override review. The register is unchanged: no override was removed, extended or authorised. |

## What it does

- Reads the override register, every time, in one read: the override register as held and what the system worked out.
- Gives one row for each rule an override does not keep to, or one row marked in order for an override that keeps to all four.
- Checks the person who authorised an override against the area authority competence on the day it was applied.
- Marks an override that expires on the day of the check as in date, with the system's sentence that says so.
- Names an override on a system the rules do not cover as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: in order, unauthorised, no risk assessment, no measure, overdue, rules silent. It judges no rule again and works out no date or figure.
- Saves the override review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the area authority, the override rules are silent; for the area authority, overrides to act on; for the area authority, every override in order.

## What it does not do

- Remove, extend or authorise an override, inhibit or bypass.
- Say that a safety system is safe to leave overridden.
- Change a setting of any safety system.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft safety system override review. For the area authority. No override is removed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Safety System Override Review".
- **The form.** One field, "Override register": the override register's id, for example SOR-1201.
- **What else starts it.** Nothing else: it is started by hand for one override register.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `SOR-1201`: every override in order, one expiring on the day of the check. Proposal: for the area authority, every override in order.
- `SOR-1202`: an override past its expiry date and one authorised without the competence. Proposal: for the area authority, overrides to act on.
- `SOR-1203`: an inhibit with no compensating measure and an override with no risk assessment. Proposal: for the area authority, overrides to act on.
- `SOR-1204`: an inhibit on a system the rules do not cover. Proposal: for the area authority, the override rules are silent.
- `SOR-1299`: the system holds no such override register. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The area authority decides whether each override is removed, extended or authorised again, and what is done about an override on a system the rules do not cover. The agent decides nothing and changes nothing.
