# Lifting and Nomination Check

For a cargo nomination by a partner of the Tolland Deep joint venture, checks the nomination against the lifting rules LN-1 to LN-5 as the company's hydrocarbons system measures them, so that the lifting coordinator sees what does not agree: the grade, the partner's entitlement available, the slot of the lifting schedule the laycan falls in, the parcel size and the vessel's vetting on the first day of the laycan. It accepts nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A cargo nomination received from a partner, or handed to the lifting desk |
| How people meet it | Work Room, Automations: the lifting coordinator reads the result |
| Reads from | The company's hydrocarbons system: the nomination, the partner's entitlement and liftings, the lifting schedule, the vessel register and the system's measure of each rule, in one read |
| Changes | Saves a draft nomination check. The nomination is unchanged: nothing was accepted, rejected or scheduled. |

## What it does

- Reads the nomination, every time, in one read: the nomination as held and what the system worked out.
- Gives one row for each lifting rule, the grade first.
- Marks a quantity exactly equal to the entitlement available as within it, with the system's sentence that says so.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, not met, expired, missing, rules silent. It judges no rule again and works out no date or figure.
- Saves the nomination check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the lifting coordinator, the lifting agreement is silent; for the lifting coordinator, points that do not agree; for the lifting coordinator, in line with entitlement and schedule.

## What it does not do

- Accept, reject or schedule a nomination.
- Move a slot or change an entitlement.
- Write to the partner.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft nomination check. For the lifting coordinator. Not accepted.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Lifting and Nomination Check".
- **The form.** One field, "Cargo nomination": the nomination's id.
- **What else starts it.** A webhook. When a nomination is received, the arrival `nomination-received` calls the workflow's webhook with the nomination's id. On the simulated company, `POST /admin/simulate/nomination-received` makes one arrive, numbered from `NOM-5570`: the first template is in line; the second's vessel vetting ends before the laycan.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `NOM-5501`: a cargo exactly equal to the entitlement available, in its slot, on a vetted vessel. Proposal: for the lifting coordinator, in line with entitlement and schedule.
- `NOM-5502`: more than the entitlement available and a laycan outside the partner's slots. Proposal: for the lifting coordinator, points that do not agree.
- `NOM-5503`: a vessel whose vetting ends before the laycan. Proposal: for the lifting coordinator, points that do not agree.
- `NOM-5504`: a grade the lifting agreement does not cover. Proposal: for the lifting coordinator, the lifting agreement is silent.
- `NOM-5599`: the system holds no such cargo nomination. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The lifting coordinator decides whether a nomination is accepted, agrees any change with the partner, and decides on a grade the lifting agreement does not cover. The agent decides nothing and changes nothing.
