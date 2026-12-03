# Bill of Materials Change Review

For an engineering change to a bill of materials, sets out from the company's ERP what the change reaches: each change line as recorded, each open production order of the parent item read against the effectivity date (affected, not affected, or in progress), the stock left of each component the change replaces or removes, and each open purchase order for one, against the rules BC-1 to BC-6. So the change board starts from one list of what it must decide. It approves no change, changes no bill of materials and touches no order, stock or purchase order.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An engineering change being raised, or a change board member starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's ERP: the change as held, and the system's row for each change line, order, stock and purchase order, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft review. The draft approves no change and leaves the bill of materials, the orders, the stock and the purchase orders as they were |

## What it does

- Reads the change, every time. One read gives the change as held and what the ERP worked out: one row for each change line, order, stock and purchase order, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: recorded, affected, not affected, in progress, stock left, no stock or cannot tell.
- Reads each open order against the effectivity date as the system does: one that starts on the effectivity date is affected.
- Says that the orders cannot be told where the change has no effectivity date.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: cannot tell, effectivity missing; orders and stock affected to decide; or no open order or stock affected.

## What it does not do

- Approve, reject or schedule a change, or change a bill of materials.
- Move an order to another revision, scrap or use up stock, or cancel a purchase order.
- Work out an effectivity date or a quantity of its own.
- Judge whether the change is a good one.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the ERP's fields and sentences.
- The company's ERP, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft change review. For the change board. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Bill of Materials Change Review".
- **The form.** One field, "Engineering change": the change's id.
- **What else starts it.** A webhook. When a change is raised, the arrival `engineering-change-raised` calls the workflow's webhook with the change's id. On the simulated company, `POST /admin/simulate/engineering-change-raised` makes one arrive, numbered from `ECN-6170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `ECN-6101`: A graphite gasket for the CP-40 from 5 Dec 2026: PRO-7106 affected, PRO-7110 in progress, PRO-7101 and PRO-7105 not affected, 35 gaskets on hand and POR-6201 open. Proposal: orders and stock affected to decide.
- `ECN-6102`: A longer bar cut for the CP-40 shaft: no open order of the shaft and no component goes out. Proposal: no open order or stock affected.
- `ECN-6103`: A third stem seal ring on the GV-50 from 2 Dec 2026: PRO-7104 and PRO-7111 both start after it and are affected. Proposal: orders and stock affected to decide.
- `ECN-6104`: A silicon carbide seal for the CP-65 from 20 Dec 2026: PRO-7102 starts before and is not affected, and 8 of the old seal are on hand. Proposal: orders and stock affected to decide.
- `ECN-6105`: A shaft sleeve on the CP-40 with no effectivity date: each of the four open orders, PRO-7110 in progress among them, cannot be told. Proposal: cannot tell, effectivity missing.
- `ECN-6199`: the system holds no such engineering change. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The change board decides whether and when the change takes effect, and what happens to the orders, the stock and the purchase orders it reaches. The agent decides nothing, approves nothing and changes nothing.
