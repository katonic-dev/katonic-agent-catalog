# Alternate Component Substitution Check

When an alternate component is proposed, sets out from the records of the company's ERP the alternate's engineering and part approvals, every released bill of materials that uses the original, every open production and purchase order that needs it, and the stock of both, against the rules AS-1 to AS-5. So the engineering change board sees what the substitution touches in one check. It changes no bill of materials and no order.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An alternate component being proposed, or a member of the engineering change board starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the proposal as held, and the system's row for each approval, assembly, open order and the stock, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft substitution check. The draft changes no bill of materials |

## What it does

- Reads the alternate component proposal, every time. One read gives the proposal as held and what the ERP worked out: a row for each approval, assembly, open order and the stock, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each, with the system's sentence and its standing as the mark.
- Lists the assemblies and open orders the substitution touches, with the quantities.
- Says which approvals are not given, or cannot be told.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: approvals missing before substitution; cannot tell, records missing; or ready to decide, with what the substitution touches.

## What it does not do

- Change a bill of materials or an order.
- Approve an alternate.
- Contact a supplier.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft alternate component check. For the engineering change board. Nothing changed.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Alternate Component Substitution Check".
- **The form.** One field, "Alternate component proposal": the alternate component proposal's id.
- **What else starts it.** A webhook. When an alternate component is proposed, the arrival `alternate-component-proposed` calls the workflow's webhook with the proposal's id. On the simulated company, `POST /admin/simulate/alternate-component-proposed` makes one arrive, numbered from `ALT-8170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `ALT-8101`: the graphite gasket is approved for the CP-40; the check lists the pump, four production orders and the open purchase order. Proposal: ready to decide, with what the substitution touches.
- `ALT-8102`: the silicon carbide seal is approved by engineering, but its part approval is only submitted. Proposal: approvals missing before substitution.
- `ALT-8103`: the sealed bearing is still pending and the original bearing is in both pumps. Proposal: approvals missing before substitution.
- `ALT-8104`: stainless bolt sets are approved; the original sits in both pumps and five production orders. Proposal: ready to decide, with what the substitution touches.
- `ALT-8105`: the composite handwheel is approved; two valve orders need the original. Proposal: ready to decide, with what the substitution touches.
- `ALT-8106`: the second source for the gate and stem is not in the item master yet. Proposal: cannot tell: records missing.
- `ALT-8199`: the system holds no such alternate component proposal. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The engineering change board decides the substitution. The agent decides nothing and changes nothing.
