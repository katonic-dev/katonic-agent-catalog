# Order Fallout: what your systems must give

The simulated operator answers one read with every order its clock counts as stopped and every order near its limit, each whole: its steps, the hours without progress against the time each step is allowed, what the inventory holds right now for the service, equipment and port the order names, and any porting request that holds the order's number. A second read gives the notes people wrote on the orders, as written. An order management system holds the orders and their steps. It does not keep a clock per step against allowed hours, and it does not bring the inventory and the porting requests beside each order. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_stopped_orders` | Read | Order management, with the network and service inventory and number portability behind it. Given an order's id, the same read for that one order |
| `list_order_notes` | Read | Order management's notes on an order, or the work notes of the field service and activation tools, by order. Given an order's id, the notes of that one order |
| `save_fallout_list` | Draft | A store for drafts that you choose. An order management system has no fallout draft of its own |

## What `list_stopped_orders` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The time counted to: 06:00 on the operator date | Computed | A rule on the date |
| The day of the list, and whether a list is held for it: the operator date alone | Computed | A rule on the date. For another day both lists are empty and the sentence says so |
| The stopped list: every order with an open step past its allowed hours, each whole as the next table gives it | Computed | A clock on the open step of every open order |
| The near-the-limit list: every order with an open step at three quarters of its allowed hours or more and not past them, each whole | Computed | The same clock. Exactly on the allowed hours is not stopped |
| The count of each list and the list's sentence | Computed | Counts |
| For each order: its record and its steps with their messages | Raw | Order management |
| For each order: the clock, the inventory records and the porting requests that name its number | Joined, then Computed | As in the next table |
| Given an order's id: that one order in the list it belongs to, or in neither with the sentence on its clock, and a refusal with the id written out for an order the system does not hold | Computed | The same clock, for one order |

## What `list_order_notes` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each note on the order asked for, or every note on file, oldest first: its id, the order it is on, when it was written, the role of who wrote it and its text as written | Raw | Order management's notes, or the notes of the field service, activation and order desk tools, by order |
| The orders that carry a note, for the whole read | Computed | A list of order ids |
| A sentence with the count of notes, and that the system does not read them | Computed | A count |
| A refusal with the id written out, for an order the system does not hold | Computed | A failed look-up |

## What each order in the list holds

| Part of the reply | Mark | What it takes |
|---|---|---|
| The order as held: id, state, category, description, order date, requested and completion dates, any cancellation with its reason | Raw | Order management |
| The order items, each with its action, its product by id and name, and for a mobile line the number and the operator it is kept from | Raw | Order management, with the product catalogue's ids |
| The customer by id and name with the account, the region, and the ids of the service, equipment and port the order names | Raw | Order management |
| The retries a named person asked for | Raw | Order management's history |
| Each step with its name, the hours it is allowed, when it started and ended, and the message it left as text | Raw | Order management's step records, with the allowed hours per step |
| Each step's state: done, open or not started | Computed | A rule on the start and end times and the order's state |
| The clock: the open step, the hours and minutes from its start to 06:00 on the operator date, whether stopped or near the limit, the time without progress in words and a sentence | Computed | A time difference against the step's allowed hours |
| The service the order names: name, kind, state, since when in service, the ports it is held on, with a sentence | Joined | Order to service inventory, then to the ports that carry it |
| Each piece of equipment the order names: name, role, site, operational state and since when, the count of its ports and the numbers of its free ports, with a sentence | Joined, then Computed | Order to network inventory, then a count of free ports |
| The port the order names: status, the service on it and the speed profile, and whether that service is the order's own, with a sentence | Joined, then Computed | Order to the port record, then a comparison of service ids |
| Whether the inventory holds the order's service on the port the order names, as same, different or cannot be told, with both | Joined, then Computed | Order beside the inventory, then a comparison |
| Each porting request that names a number of the order, with its status and whether it holds the number, with a sentence | Joined | Order to number portability, matched by number |
| For an order cancelled after its provisioning step ended, a sentence that no step takes the service off the network | Computed | A comparison of two times on the order |
| A record the inventory does not hold, said so in a sentence | Computed | A failed look-up |

## What the agent takes as given

The agent counts no hour. Stopped, near the limit, the hours without progress in words, the free ports of a piece of equipment, whether a port carries the order's own service and whether the inventory holds the service on the port the order names are all the system's. The system reads no note. The order reader reads the notes, and the code steps choose each mark from the system's fields and the checked reading by a fixed rule, in a fixed order, and write the system's sentences and the notes as they stand. Your layer returns the same clock and the same comparisons. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_fallout_list` stores nothing and answers with a reason when:

- a row names an order the system does not hold;
- an order is named in more than one row;
- a row marked stopped, stopped same cause, not stated or disagree names an order the clock does not count as stopped;
- a row marked stopped, same cause names fewer than two orders;
- no row is sent, or a mark or the proposal is not one of the fixed choices;
- a save for one order holds another row than the one row that names that order alone.

What the notes say of a row, and notes for the order desk on the whole list, are optional, and are stored only when given.

Your layer makes the same checks, or the code step before the save does. The check against the clock needs your layer to count the clock again at the time of the save.

## Where the draft is kept

The simulated operator keeps each version of the fallout list with who wrote it, a time and a version number, and keeps earlier versions. The row of one order asked for by its id is kept apart from the fallout list, with versions of its own for that order. Beside the draft it stores the time it counted to and the clock's own figures for each order named. No order changes state, no step is retried, no port is assigned and nothing is cancelled. Choose where drafts live in your estate: a table beside order management is enough. The desk reads them with `list_order_drafts`, and the rows of one order with that order's id. Retrying a step, cancelling an order and deciding a porting request are separate changes for a named person, which no agent holds.

## What reaches the model

Two agent steps call the published order reader, which holds two reads: the list of stopped orders and the notes on the orders. Its first message is one sentence with the order asked for, or none for the whole list, and the day. Its second message is either one fixed sentence that asks for the word unchanged, or the first message, the faults code found in its answer and that answer. Its reads hold personal data: the customer's name and account, the number of a mobile line, the step messages, and whatever a note says, such as when a customer is away from home or which card was sent. Run the reader on a model your data may go to.

## The largest piece of work

A step clock in order management: the allowed hours of each step, the hours each open step has run to a fixed time of the morning, and the stopped and near-the-limit lists from it. Beside it, a read that brings the live inventory record of the service, equipment and port, and any porting request that holds the number, to each order. The notes are often in other tools than order management, such as field service and activation: a read that gathers them by order is the second piece.
