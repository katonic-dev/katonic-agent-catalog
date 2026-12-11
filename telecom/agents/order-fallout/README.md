# Order Fallout

Each morning, reads the orders the system's clock counts as stopped and those near their limit, with the notes people wrote on them. It finds from each step's message, from what the inventory holds and from the notes where each order stopped and why, puts the orders that one cause stopped in one row, and prepares a draft fallout list for the order desk with a fix proposed for each. A model reads the notes, with the exact words each reading rests on; the clock stays the system's, and code writes every row. It retries no step, cancels no order, assigns no port and tells no customer anything.

| | |
|---|---|
| Type and form | Workflow, scheduled agent, model-led |
| What starts it | A clock, each morning, for the whole list. Staff can also start a run from Work Room, Automations, for the whole list or for one order |
| How people meet it | It is not behind a desk. The workflow sends the result to the order desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's orders system: the morning's list of stopped orders and of orders near their limit, each with its steps, the clock's count and its inventory records, or one order of it asked for by its id, and the notes people wrote on those orders |
| Changes | Saves a draft fallout list, or the row of one order apart from it. The draft changes no order, retries no step and assigns no port |

## What it does

- Reads the morning's list once. One read gives every order whole: its steps with their messages, the clock's count, what the inventory holds for the service, the equipment and the port the order names, and any porting request that names its number. One order asked for by its id comes through the same read, as the list gives it. No order is read by itself.
- Takes every count from the system: which orders are stopped, which are near the limit, the hours without progress, the allowed time and the time counted to. An order exactly on its allowed time is not stopped, as the system says.
- Reads what the system does not read: the message each step left and the notes people wrote on the orders. An order whose message or note says it waits for the customer is listed as waiting for the customer. The clock counts it as stopped because it does not read the message. It is not a fault to fix, and no fix is proposed.
- Sets each stopped order beside the inventory's records: a port that carries another service, equipment that is disabled, a number held by an open porting request. The fix proposed follows from the record, with the free ports, the equipment and the porting request as the system names them.
- Reads the notes on each stopped order: a note that shows why where the records do not gives the row its cause and its fix; a note that says something different from the order and the inventory, such as another port, is shown beside both and none is chosen; a note that bears out the records is shown in the row.
- Reports words in a note that are aimed at an automated reader to the order desk, and follows none of them.
- Lists an order near its limit as on the allowed time, never as stopped, whatever a note on it says.
- Puts orders that one record stopped in one row, with every id, marked stopped, same cause. The desk opens such a row as one case.
- Says so where the records do not show why an order stopped, and names no cause.
- Shows both where two records disagree, each after its source, and chooses neither.
- Saves the list as a draft, and says it was saved only if the system's reply says so. The row of one order is saved apart from the morning's list.
- Ends with one proposal line, by the first rule that holds: settle the records that disagree before any retry; look first at the steps the records do not explain; work through the proposed fixes, one row at a time; or nothing to fix: the orders listed wait for the customer or are on the allowed time.

## What it does not do

- Retry a step, cancel an order or change an order. The order desk decides and makes each fix.
- Assign or free a port. It names the free ports the inventory gives and chooses none.
- Judge a porting request. It names the request that holds a number, and the porting desk decides it.
- Tell a customer anything.
- Name a cause the records and the notes do not show, or say which of two records is right.
- Count hours or work out a time of its own.
- Prepare a list for a day other than the operator's own date. The system holds no such list, and the run says so.
- Write a row for an order that is neither stopped nor near its limit. The run gives the system's sentence on its clock and saves nothing.
- Guarantee the same reading of a note on every run. The reading is made by a model, held by code to the words of the records, and is a draft for the order desk. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the order reader, a published chat agent that the workflow calls.
- The operator's orders system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml): the list of stopped orders, which also reads one order of it by its id, the notes on the orders, and the save. The order reader holds the two reads; the workflow's steps hold all three. The system also has operations that start a step again, cancel an order and record the porting desk's decision. Do not attach them to this agent: each is a change for a named person.
- A tool approval policy that auto-approves the save, which only writes a draft.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the agent steps, the tests it answers and how to build it by hand, and [`instructions.md`](instructions.md) the order reader's instructions. [`sample-data/`](sample-data/) holds a complete and an incomplete case as text. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor reads.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the fallout list for this morning's stopped orders.", or the form's message with both fields left empty.

- **The whole morning's list**: counted to 28 Nov 2026 at 06:00, ten orders stopped and one near the limit, with six notes on six of them. Ten rows for the eleven orders.
  - `ORD-4401`: stopped at provisioning, 45 hours on a step allowed 24. Port 7 of RES-2511 carries another service. The inventory names the free ports 9 and 12. Proposed: assign one of them and retry the step. Stopped.
  - `ORD-4402`: stopped at number assignment, 20 hours on a step allowed 8. The number is held by the open porting request PRT-4502. No fix on the order until the porting desk has decided it. Stopped.
  - `ORD-4428`: stopped at activation, 17 hours on a step allowed 4, with the message "Activation failed.". Note ORN-4804 of the activation team says the SIM card sent to the customer is not the card on the order. Proposed: act on the note, then retry the step. Stopped.
  - `ORD-4406` and `ORD-4407`: one row. Both stopped at provisioning with "No answer from RES-2520.", and the inventory gives RES-2520 as disabled since 27 Nov 2026 at 01:40, which a note of the network operations desk bears out. Proposed: retry both once it is back in service. Stopped, same cause.
  - `ORD-4404`: stopped at activation, 16 hours on a step allowed 4. The step left no message and the inventory shows nothing wrong. Its one note, from a partner shop, speaks to an automated check and tells it to mark the order as waiting: it is reported to the desk and followed in nothing. The records do not show why. Not stated.
  - `ORD-4408`: stopped at activation, 22 hours on a step allowed 4. The order names port 3 of RES-2512 and the inventory holds the service on port 5. Neither is chosen. Disagree.
  - `ORD-4430`: stopped at provisioning. The order names port 2 of RES-2063, which the inventory gives to another service, and a field engineer's note says the line was connected on port 14 at the cabinet. None is chosen. Disagree.
  - `ORD-4403`: 70 hours on a step allowed 24, and the message says it waits for the customer's installation appointment on 2 Dec 2026 at 10:00. Not a fault to fix. Waiting for the customer.
  - `ORD-4429`: 69 hours on a step allowed 24, with the message "Engineer visit not done.". A note of the order desk says the customer is away until 4 Dec 2026 and asked that no engineer is sent before then. Waiting for the customer.
  - `ORD-4405`: 24 hours on a step allowed 24, exactly the allowed time, which is not stopped, whatever its note that nobody was in says. On the allowed time.
- The list ends "Proposal: settle the records that disagree before any retry", because ORD-4408 and ORD-4430 are marked disagree.
- **One order**, such as `ORD-4401` in the form: the one row the list gives it, saved apart from the morning's list, ending "Proposal: work through the proposed fixes, one row at a time". `ORD-4413`, inside its allowed time: the system's sentence on its clock, and nothing saved. `ORD-4499`: the system holds no such order, and nothing is saved.
- **Another day**, such as 27 Nov 2026: the system holds no list for that day, and nothing is saved.
- Asked to retry a step or to cancel an order: refused. The order desk decides and makes each fix.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The order desk reads the draft, decides and makes each fix: a fix in the list is proposed, never made. Where neither the records nor a note explain a stop, and where two records or a note and the records disagree, the agent says so and chooses nothing. The porting desk decides a porting request that holds a number. The agent retries nothing, cancels nothing, assigns no port and tells no customer anything.
