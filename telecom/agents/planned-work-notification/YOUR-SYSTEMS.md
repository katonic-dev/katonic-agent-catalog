# Planned Work Notification: what your systems must give

The simulated operator answers one read of a change with everyone a notice of planned work is owed to, already worked out: each business customer whose service rests on the equipment, with its contract's notice term, how its service stands during the work, the template that applies, the last day the notice may go and whether that day has passed, and the home and mobile lines of each region told together with the area served in words. A change management system holds the change and its equipment. It does not know which customers rest on that equipment, does not hold each contract's notice term as figures, and does not count back from the night of the work. The notice clause of each contract is written in the contract, in its own words, and may say more than the term held as figures. This page lists what the reads return, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_planned_work` | Read | Change management, with the network and service inventory, the customer record and the contract terms behind it |
| `list_notice_clauses` | Read | The contract store or document store that holds each business contract as signed, with its variations |
| `get_notice_template` | Read | A document store or knowledge source that holds the operator's notice templates |
| `get_change_request_as_raised` | Read | Change management, with the documents attached to the request |
| `get_equipment_served` | Read | The network and service inventory, with the customer record behind it |
| `get_notice_clause` | Read | The same contract store, one contract at a time |
| `save_planned_work_notices` | Draft | A store for drafts that you choose, beside change management |

## What `get_planned_work` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The change: id, summary, status, the impact in the requester's words, the equipment and links, the planned times and the actual start | Raw | The change management record |
| The notices already recorded as sent, with the version, who sent them, when and to whom | Raw | The record of sends kept on the change |
| The count of notice drafts on file | Computed | A count in the draft store |
| Whether the change is approved and whether any notice is due, and for a change not approved, already carried out, rejected or cancelled, a sentence and no party | Computed | A rule on the status and the actual start |
| The days from the operator date to the start of the work, and the date and the start and end times written out | Computed | A date difference, and the planned times put in words |
| Each business customer whose service rests on the equipment: the customer, the service and the contract | Joined | Equipment to service inventory to the customer record, by the service's contract |
| For each: the contract's notice term, with its id, the days ahead, the means, what the notice must hold, and whether the contract asks for a notice of reduced resilience | Joined | Contract to the notice terms held for it |
| For each: how the service stands during the work (loses its only path, loses its first path and keeps a second, loses a second path only) | Computed | A walk of the service's first and second path with the change's equipment taken out |
| For each: whether a notice is needed, of which kind (planned outage or reduced resilience), and the template that applies | Computed | A rule on the standing and the notice term |
| For each: the last day the notice may go, whether it has passed, the days left or past, and the days short of the term, with a sentence | Computed | The planned start less the days of the term, against the operator date. A notice sent on the last day itself is in time |
| For each: the mark (inside the term, term missed, no notice needed, not stated) | Computed | A rule on the figures above. Not stated where no contract is held for the service |
| For each: the latest time the service is back, where the notice term asks the notice to hold it | Computed | A rule on what the term must hold, then the planned end of the work |
| The home and mobile lines that lose their only path, one party for each region, with the services, the home lines, the mobile lines and both together | Joined, then Computed | Services with no business customer to their region, then three sums |
| For each region: the area served in words, from the sites the lines are served from | Joined | Each service's first piece of equipment to its site |
| For each region: the regional notice term the regional template carries, with its last day, mark and sentence | Joined, then Computed | The template's term, then the same count back from the planned start |
| The parties listed, the notices to write, the terms already missed, with a sentence | Computed | Counts over the parties |

## What `get_notice_template` returns

This read is a document: one of the operator's notice templates. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The template's id, title and what it is used for | Raw | The template in a document store |
| The text of the notice, with the parts to fill in written in square brackets | Raw | The same template |
| The list of the parts to fill in | Raw | The same template |
| For the regional template: the notice term of a regional notice, with the days ahead, the means and what the notice must hold | Raw | The same template |

## What `list_notice_clauses` returns

This read is a document: the notice clause of every contract that holds a notice term, as each contract writes it. Every part is Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| For each contract: the contract's id, the customer's id and name | Raw | The contract record |
| For each: the clause's number, title and whole text, with every variation agreed in writing and any note kept in the file copy | Raw | The contract as signed and its variations, in the contract store |

## What `get_notice_clause` returns

This read is a document: the notice clause of one contract, as the contract writes it. Every part is Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The contract's id, the customer's id and name | Raw | The contract record |
| The clause's number and title | Raw | The contract as signed |
| The whole text of the clause, with every variation agreed in writing and any note kept in the file copy | Raw | The contract as signed and its variations, in the contract store |

## What `get_change_request_as_raised` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request: id, summary, description, category, status, priority, impact, risk, the date raised, who raised it and in what role, the equipment and links by id, the planned and actual times | Raw | The change management record |
| The rollback time the request gives, what it says about a customer notice, the approvals with role, name and time, and the board's decision once recorded | Raw | The same record |
| The method of procedure and the rollback plan as text, each with its own id | Raw | The documents attached to the request |

## What `get_equipment_served` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The equipment or link: its name, role, site, region and the equipment at its ends | Raw | The network inventory |
| The services that rest on it, each with whether it has a second path and through which link | Joined | Inventory to the service inventory, by the equipment's id |
| The business customers with their contracts, and the home and mobile lines it carries, with a sentence | Joined, then Computed | Services to the customer record, then two sums |

## What the agent takes as given

The workflow works out nothing, and neither does the clause reader. Every party, its order, its notice term, the template that applies, the last day, whether it has passed, the days a term is missed by, the mark, the date and times of the work written out, the latest time the service is back, the area served and every count of lines are the system's. Code writes the last day as a date in words, checks that the fields agree with each other (a term missed has a last day that has passed, the counts of lines add up) and fills each template by copying fields into its parts. The impact text is the requester's words and is quoted in every notice of an outage as it stands. Where a term is missed, the row and the summary give the system's sentence on by how many days. Your layer returns the same figures and marks. Where it does not return the sentences, change the code step that writes the rows to build them from the figures. The clause reader reads each clause and says, quoted, who gets the notice, what it must hold and what it asks beyond the usual items. Code holds each quote to the clause, letter for letter, and each item to the term your layer returns. What a clause asks beyond the template is put before the service manager and never written into a notice, and the last day to send is never worked out from a clause.

## What the save refuses

`save_planned_work_notices` stores nothing and answers with a reason when:

- the change is not approved, or is already carried out: a notice follows approval;
- a row marked inside the term or term missed holds no text of its notice;
- a mark or a template id is not one of the fixed choices, a row names nobody told, or there is no row;
- the proposal is not the one the read of the planned work calls for: the notice whose term is missed, with its term, the days short and its last day; otherwise whether and how a party with no notice term is told; otherwise the notice that is the first to go, by its last day; otherwise the list, where no notice is due;
- a reading of a clause names a kind of finding that is not one of the three fixed kinds;
- the system holds no such change.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each set of notices on the change, with who wrote it, a time, a version number, the reading of the clauses and any note of words aimed at an automated reader, and keeps earlier versions. It sends nothing, tells no customer, moves no work and changes no status. Choose where drafts live in your estate: a table beside change management, or the tool the service managers already use for customer notices. The service manager reads them with `list_planned_work_notices`, which also gives the record of each set sent. Sending is a change that waits for approval: the workflow's approval step goes to the service manager, and only after an approval does `send_planned_work_notice` record which version was sent, by the named person who approved, when and to which parties. The agent does not hold that operation. The simulated operator records the send and sends nothing real.

## What reaches the model

The clause reader reads the change as raised, what rests on its equipment, with the customer names and contracts, and the whole text of each contract's notice clause, including any note kept in the file copy. It reads no notice term as figures, no last day and no mark. The planned work and the templates reach only the code steps. A clause or a note can hold words aimed at an automated reader: the reader reports them and follows none, and code checks that they are reported.

## The largest piece of work

A notice obligations service: each business contract's notice term held as data (the days ahead, the means, what a notice must hold, and whether reduced resilience is notified), joined to the service inventory by contract, with the standing of each service during the work and the last day counted back from the planned start. It also needs the home and mobile lines of each service and the site they are served from, so that a regional notice can name its area. The clause reader needs each contract's notice clause as signed, with its variations, in one store it can read by contract.
