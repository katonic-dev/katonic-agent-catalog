# Material Planning Exception Review

Each working day, sets out from the records of the company's ERP one planner's exception messages from the night's planning run, grouped by item: whether each still stands against the order it names, the action it asks for (pull in, push out, cancel, past due) and the figures behind it, each against the rules SY-1 to SY-5. So the production planner works one list of actions to confirm. It firms, moves and cancels nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The daily clock, once for each planning run of the night, or a planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the planning run as held, and the system's row for each exception message, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft exception review. The draft moves no order |

## What it does

- Reads the planning run, every time. One read gives the run as held and what the ERP worked out for the company date: a row for each message, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each message, grouped by item, with the system's sentence and its standing as the mark.
- Gives each standing message its action and the figures behind it.
- Says which messages the records already settle, and why.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: actions to confirm; cannot tell, records missing; or nothing left to act on.

## What it does not do

- Firm, move or cancel an order.
- Contact a supplier.
- Change a planning parameter.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft planning exception review. For the production planner. No order moved.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Material Planning Exception Review".
- **The form.** One field, "Planning run": the planning run's id.
- **What else starts it.** A clock. Each working day at 06:15 the clock starts one run for each planning run of the night, with the run's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `MPR-7701`: the run asks to pull in the motor couplings and push out the terminal box gaskets; both orders are still where the run found them. Proposal: actions to confirm.
- `MPR-7702`: the run asks to cancel the impeller nut order, and the drain plug order is past due. Proposal: actions to confirm.
- `MPR-7703`: one order was already pulled in and the other already cancelled: nothing left to act on. Proposal: nothing left to act on.
- `MPR-7704`: one message names an order the ERP does not hold and another an item with no stock record. Proposal: cannot tell: records missing.
- `MPR-7705`: the name plate order due today is not past due, and the run still asks to pull in the next one. Proposal: actions to confirm.
- `MPR-7706`: the night's run gave this planner no exception message. Proposal: nothing left to act on.
- `MPR-7799`: the system holds no such planning run. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The production planner firms, moves or cancels each order the messages name. The agent decides nothing and changes nothing.
