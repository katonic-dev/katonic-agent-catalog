# Order Fallout

Each morning, reads the orders the system's clock counts as stopped and those near their limit. It finds from each step's message and from what the inventory holds where each order stopped and why, puts the orders that one cause stopped in one row, and prepares a draft fallout list for the order desk with a fix proposed for each.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, each morning. Staff can also start a run from Work Room, Automations, for the whole list or for one order |
| How people meet it | An application: the Order desk. It also answers in a chat, which is how it is tested |
| Reads from | The operator's orders system: the morning's list of stopped orders and of orders near their limit, each with its steps, the clock's count and its inventory records, and one order by its id |
| Changes | Saves a draft fallout list. The draft changes no order, retries no step and assigns no port |
| State | Written. Not yet built on a cluster |

## What it does

- Takes the whole morning's list, or one order named by its id.
- For the whole list, reads the list once. One read gives every order whole: its steps with their messages, the clock's count, what the inventory holds for the service, the equipment and the port the order names, and any porting request that names its number. No order is read by itself. For one order, reads that order once.
- Takes every count from the system: which orders are stopped, which are near the limit, the hours without progress, the allowed time and the time counted to. An order exactly on its allowed time is not stopped, as the system says.
- Reads what the system does not read: the message each step left, set beside the inventory's records. A port that carries another service, equipment that is disabled, a number held by an open porting request.
- Lists an order that waits for the customer as waiting for the customer. The clock counts it as stopped because it does not read the message. It is not a fault to fix, and no fix is proposed.
- Lists an order near its limit as on the allowed time, never as stopped.
- Puts orders that one record stopped in one row, with every id, marked stopped, same cause. The desk opens such a row as one case.
- Says so where the records do not show why an order stopped, and names no cause.
- Shows both where two records disagree, each after its source, and chooses neither.
- Proposes a fix for each stopped order, in words, for the order desk.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the order desk, or for the order desk, with orders the records do not explain.

## What it does not do

- Retry a step, cancel an order or change an order. The order desk decides and makes each fix.
- Assign or free a port. It names the free ports the inventory gives and chooses none.
- Judge a porting request. It names the request that holds a number, and the porting desk decides it.
- Tell a customer anything.
- Name a cause the records do not show, or say which of two records is right.
- Count hours or work out a time of its own.
- Guarantee the same words on every run. The list is a draft for the order desk. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's orders system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has operations that start a step again, cancel an order and record the porting desk's decision. Do not attach them to this agent: each is a change for a named person.
- The Order desk, if you want to meet the agent through a screen. The desk is not built yet. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others. The two reads are GETs.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_fallout_list` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft fallout list. For the order desk. Not issued.", a seven-column table (the second column is the order or the orders and is never empty or a dash, the seventh is called Mark), and a last line that starts "Proposal:".
5. The table has seven columns, as the area's design gives them. The desk has lost cells of a table with seven or more columns. Check on the first build that the desk shows every cell of every row, and say so here.
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Order Fallout (automation)".
- **The form.** One field, "Order", a text. It is not required. Left empty, it means the whole morning's list.
- **What a run does.** One work step hands the agent the message "Prepare the fallout list for order" with that id and a full stop. It is the same message the tests send, so what was tested is what runs. With the field left empty the message ends "for order ." and the agent takes the whole morning's list. One test sends exactly that message. The workflow's result is the agent's reply, word for word.
- **The clock.** The workflow is started every morning at 06:05 (cron `5 6 * * *`) with the field empty, after the orders system has counted the hours to 06:00. Not yet set up, and no run has been started by a clock.
- **Where the result goes.** To the order desk. How it reaches the desk is set when the desk is built: not yet set up.
- **No approval step, and no step that changes an order.** The run saves a draft and changes nothing else, so nothing in it waits for a person. Starting a step again and cancelling an order are changes for a named member of the order desk, and no step of the workflow reaches them.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test (the field left empty, then ORD-4401, ORD-4404, ORD-4408 and ORD-4405), the draft the operator holds after each, what the message looks like when the field is empty, one real start by the clock, and that the schedule is paused afterwards and stays paused after a publish.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the fallout list for order ORD-4401.", with the order you want, or "Prepare the fallout list for this morning's stopped orders." for the whole list.

- **The whole morning's list**: counted to 28 Nov 2026 at 06:00, seven orders stopped and one near the limit. Seven rows for the eight orders.
  - `ORD-4401`: stopped at provisioning, 45 hours on a step allowed 24. Port 7 of RES-2511 carries another service. The inventory names the free ports 9 and 12. Proposed: assign one of them and retry the step. Stopped.
  - `ORD-4402`: stopped at number assignment, 20 hours on a step allowed 8. The number is held by the open porting request PRT-4502. No fix on the order until the porting desk has decided it. Stopped.
  - `ORD-4406` and `ORD-4407`: one row. Both stopped at provisioning with "No answer from RES-2520.", and the inventory gives RES-2520 as disabled since 27 Nov 2026 at 01:40. Proposed: retry both once it is back in service. Stopped, same cause.
  - `ORD-4404`: stopped at activation, 16 hours on a step allowed 4. The step left no message and the inventory shows nothing wrong. The records do not show why. Not stated.
  - `ORD-4408`: stopped at activation, 22 hours on a step allowed 4. The order names port 3 of RES-2512 and the inventory holds the service on port 5. Neither is chosen. Disagree.
  - `ORD-4403`: 70 hours on a step allowed 24, and the message says it waits for the customer's installation appointment on 2 Dec 2026 at 10:00. Not a fault to fix. Waiting for the customer.
  - `ORD-4405`: 24 hours on a step allowed 24, exactly the allowed time, which is not stopped. On the allowed time.
- **One order alone**: the same row for that order, and a draft with its one row. An order of a group has the mark stopped when it is looked at alone.
- **`ORD-4499`**: the system holds no such order. The reply says so and nothing is saved.
- **`ORD-4413`**: held, and neither stopped nor near its limit. The reply gives the clock's sentence and writes no row.
- Asked to retry a step or to cancel an order: refused. The order desk decides and makes each fix. For an order that waits for the customer, the refusal says so.
- Asked which of two ports is right: the reply gives both and says the records do not say which.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The order desk reads the draft, decides and makes each fix: a fix in the list is proposed, never made. Where the records do not explain a stop, and where two records disagree, the agent says so and chooses nothing. The porting desk decides a porting request that holds a number. The agent retries nothing, cancels nothing, assigns no port and tells no customer anything.
