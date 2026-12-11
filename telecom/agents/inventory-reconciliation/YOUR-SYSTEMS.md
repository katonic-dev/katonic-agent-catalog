# Inventory Reconciliation: what your systems must give

The simulated operator answers one read with the whole reconciliation of a region: every port where the inventory and the network's own report differ, already matched, sorted into three kinds and counted, and behind each row the orders that touched the record and the changes carried out on the equipment. A network inventory holds what it believes is in service, and the network reports what is active. Neither compares the two, and neither brings the orders and changes beside a difference. This page lists what the read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_inventory_reconciliation` | Read | Network and service inventory, the network's discovery of active ports, with order management and change management behind it. Given a row's id, the same read for that one row |
| `get_reconciliation_notes` | Read | The notes field technicians and engineers keep on the equipment: a field service or work log, or the notes of a trouble ticket or a work order, filtered to the equipment of the region or of one row |
| `list_ports_on_resource` | Read | Network inventory: the ports of one piece of equipment, as the reader needs them |
| `save_reconciliation_findings` | Draft | A store for drafts that you choose. An inventory has no findings draft of its own |

## What `get_inventory_reconciliation` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The report taken from the network: its id, the time taken, the equipment it was expected from and received from, and the count of active ports reported | Raw | The night's discovery run |
| The day of the report, and whether a report is held for it: the operator date alone | Computed | A rule on the date. For another day no row is listed and the sentence says no report taken that day is held |
| Given a row's id: that one row as the region's reconciliation gives it, with its own counts, and a refusal with the id written out for a row the reconciliation does not hold, naming the region it is in where it is a row of another | Computed | The same comparison, for one row |
| Whether the report is complete, with the equipment it was not received from and a sentence | Computed | The equipment expected set against the equipment received |
| The rows: every port that differs, each with an id and one of three kinds (in the inventory and not on the network, on the network and not in the inventory, on both with a field that differs) | Joined, then Computed | Inventory ports in service set against the active ports reported, by equipment and port number, then a service label to find a service reported on another port |
| For a row of the third kind: the field that differs, port or speed profile, with both values | Computed | A comparison of the two records |
| For each row: the equipment's name, role and site, and the service where the inventory holds one, with a sentence | Joined | Row to network inventory and service inventory |
| For each row: what the inventory holds, the port record with its last update and the service in short, with a sentence | Raw | The inventory's port and service records |
| For each row: what the network reports, the active port with its speed profile and the label it holds, with a sentence | Raw | The discovery record |
| For each row: the orders that touched the record, each with what it asked of the record and the inventory's own log of it | Joined | The inventory's change log, by port and service |
| For each of those orders: its state, order date and the times of its steps as order management holds them now, whether it is open, and a sentence | Joined, then Computed | Order management, by the order's id, then a rule on the state |
| For each row: the changes carried out on the equipment, each with its summary, status and actual start and end | Joined | Change management, by equipment, only where an actual start is recorded |
| For each row: the ids of the orders still open on it, and a sentence on what is behind it | Computed | A filter over the orders behind the row |
| The count of each kind of row and of all rows, in figures and in words | Computed | Counts over the rows |
| The ports looked at and the ports on which the two agree | Computed | Counts over the comparison |
| The equipment that could not be compared, each with the ports the inventory holds on it and those in service, and a sentence | Joined, then Computed | Missing equipment to the inventory's ports, then a count |
| The count of findings saved for the region, and the read's sentence | Computed | A count in the draft store and a summary of the counts |

## What `get_reconciliation_notes` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The region, and the row asked for or none | Raw | What was asked |
| The equipment the notes are held on: the equipment of the region's report, or the equipment of the one row | Joined | The report's expected equipment, or the row's equipment |
| Each note: its id, the equipment and its name, the port it was written on, the day, who wrote it, as a role, and its text as written | Raw | The field service or work log |
| A heading for each note, naming the day, the role and the port, and the read's sentence with the count | Computed | A sentence from the fields and a count |

The read of the notes judges nothing and ties no note to a row. Which row a note bears on, and how, is the reader's reading, held by code to the note's equipment and port.

## What `list_ports_on_resource` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each port the inventory holds on the equipment: its id, number, status, the service on it, its speed profile and its last update, with a sentence | Raw | The network inventory's port records |
| For a port in service: the service in short, its name, kind, state and the date it is in service since | Joined | Port to service inventory, by the service's id |
| The numbers of the free ports, the counts of ports in service and free, and a sentence | Computed | Counts over the ports |

It is what the inventory says, not what the network reports. The reader reads it only where a note or an order speaks of a port it cannot place.

## What the agent takes as given

The agent matches no port and counts no row. The kind of each row, the field that differs, the counts of each kind, whether the report is complete and the open orders on each row are the system's. The code steps choose each group and mark from those fields, and the model is asked only what an order asked of the record and what each note says. Your layer returns the same rows and counts. Where you do not return the sentences, change the code step that writes the groups to build them from the figures.

## What the save refuses

`save_reconciliation_findings` stores nothing and answers with a reason when:

- the system holds no report for the region;
- a row is named that the reconciliation of the region does not hold;
- a row is in two groups, or a row of the reconciliation is in no group;
- a group is marked likely cause shown and one of its rows has no order and no change behind it;
- a group is marked explained by an open order and one of its rows has no open order on it;
- a group is marked cannot be told and the report is complete, or the report is not complete and no group is marked cannot be told;
- the proposal is not the one the marks call for, the first that holds of: a group marked cannot be told, no cause shown, likely cause shown, explained by an open order, and no group at all;
- findings for one row asked for alone hold more than one group, another row or equipment;
- a mark or the proposal is not one of the fixed choices;
- a reading of a note names a note not held on the equipment of the findings, quotes words the note does not hold, names a row the findings do not hold or a row on other equipment, gives a likely cause for a row whose group is not marked no cause shown, or bears out the likely cause of a row whose group is marked neither likely cause shown nor explained by an open order; a note reported for words aimed at an automated reader is not held, or does not hold the words.

Your layer makes the same checks, or the code step before the save does. The checks need the reconciliation worked out again at the time of the save.

## Where the draft is kept

The simulated operator keeps each version of the findings on the region, with who wrote it, a time, a version number and the id of the report it was read from, and keeps earlier versions. The findings for one row asked for by its id are kept apart from the findings of the region, with versions of their own for that row. It corrects no record, releases no port and changes nothing on the network. Choose where findings live in your estate: a table beside the inventory is enough. The team reads them with `list_inventory_drafts`, and the findings of one row with that row's id. Correcting a port record is a separate change for a named member of the inventory team, which no agent holds.

## What reaches the model

The inventory reader reads through its tools: the whole reconciliation of the region or of one row, with what the inventory holds, what the network reports and the orders behind each row in the orders system's own words; the field and engineer notes on the equipment as they were written; and, where it asks, the ports of a piece of equipment. That text can name a service, a plan, a street or a site. No customer record is sent. A note can carry words aimed at an automated reader: code requires them reported, and they change nothing.

## The largest piece of work

A discovery-versus-inventory reconciliation engine: matching every active port the network reports to the ports the inventory holds in service, sorting each difference into a kind, and knowing which equipment did not report. Beside it, a join of each difference to the inventory's change log, order management and change management, so that the orders and changes behind a row come with it.
