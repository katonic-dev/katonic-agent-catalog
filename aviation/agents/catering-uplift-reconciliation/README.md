# Catering Uplift Reconciliation

Reconciles one day's catering uplift from the home base, for the catering accountant: one row for each departure, from the caterer's load records and departure control's passenger counts.

| | |
|---|---|
| Type and form | Workflow, started by the clock each day |
| What starts it | The clock early each day for the day before, or the catering accountant asking for one day |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the day with every departure's uplift measured |
| Changes | Saves a draft catering reconciliation on the day. It pays, credits and queries no one |

## What it does

- Reads the day's departures from the home base with the passengers flown, the crew on board and the meals loaded.
- Gives one row for each departure: the meals ordered (one for each passenger and crew member) and the meals loaded.
- Takes a load of up to two spares over the order as matching; exactly two over matches.
- Marks a departure with no load recorded cannot tell.
- Saves the reconciliation as a draft and proposes what the catering accountant looks at first.

## What it does not do

- Pay, credit or query the caterer, or say that any of these is due.
- Change an uplift record or a passenger count.
- Name a cause for a load that differs.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft catering reconciliation. For the catering accountant. Not a payment or a credit.", a five-column table (the first column is # and the fifth is called Mark) with one row for each departure, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Catering Uplift Reconciliation".
- **The form.** One field, "Day (leave empty for the day before)": the day, such as 2027-01-30 or 30 Jan 2027; left empty, the day before the company date.
- **What else starts it.** The clock starts it early each day with the field empty, for the day before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-11-29`: every load within the spares; every flight matches.
- `2026-11-28`: 12 meals over the order; a flight over-loaded.
- `2026-11-27`: 12 meals short; a flight short-loaded.
- `2026-11-26`: a load not recorded; uplift records to complete.
- `2026-11-01`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The catering accountant decides on any query, credit or payment to the caterer, and has a missing load recorded.
