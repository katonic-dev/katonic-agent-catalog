# Change Request Review: what your systems must give

The simulated operator answers one read of a change request with the request, its documents as text, and every figure a change rule turns on already worked out: the minutes outside the window, the working days since the request was raised, the room for the rollback, the days in a freeze and the other changes on the same night. It also says how each service stands during the work and which equipment stands at a core site. The model agent of this workflow, the change reader, reads the request plainly, as it was raised, with three more reads that work nothing out. A change management system holds the request and its attachments. It does not count working days, does not know which other change takes the second path of a service, and does not measure a rule. This page lists what the reads return, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_change_request` | Read | Change management, with the network and service inventory, the customer record and the change calendar behind it |
| `get_change_request_as_raised` | Read | Change management, with the documents attached to the request |
| `list_change_requests` | Read | Change management, searched by status, equipment, date of planned start or words |
| `get_equipment_served` | Read | The network and service inventory, with the customer record behind it |
| `get_change_rules` | Read | The operator's change policy, held in change management or in a document store |
| `save_change_review` | Draft | A store for drafts that you choose, beside change management |

## What `get_change_request` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request: id, summary, description, category, status, priority, impact, risk, the date raised, the equipment and links by id, the planned and actual times | Raw | The change management record |
| Who raised it, and whether that is the operator's own team or a partner operator | Raw | The same record |
| The rollback time the request gives, what it says about a customer notice, the approvals with role, name and time, and the board's decision once recorded | Raw | The same record |
| The method of procedure and the rollback plan as text, each with its own id | Raw | The documents attached to the request |
| The count of reviews and of notice drafts on file | Computed | A count in the draft store |
| For each piece of equipment or link: its name, role, site, region and the equipment at its ends | Joined | Request to inventory, by the equipment's id |
| For each: the services that rest on it, the business customers with their contracts, the home and mobile lines, and what loses every way to the core if it fails, with a sentence | Joined, then Computed | Inventory to service inventory to the customer record, then a walk of the topology and two sums |
| The ids the request names that the inventory does not hold | Computed | A comparison of the request with the inventory |
| How each service stands during the work (loses its only path, loses its first path and keeps a second, loses a second path only), the worst over the request's equipment, with a sentence | Computed | A walk of each service's first and second path with the request's equipment taken out |
| The maintenance window of each region the equipment is in, set on the date of the planned start, with a sentence | Joined, then Computed | The equipment's region to the change calendar, then the window's times on that date |
| The freeze periods, each with its first and last day | Raw | The change calendar |
| Whether equipment stands at a core site, and which | Joined | Equipment to the kind of its site. A link that ends at a core site does not count |
| CR-3: the minutes of the planned work before the start or after the end of the window | Computed | The planned times against each window. Work that ends exactly at the end is inside |
| CR-5: every other change still to be decided or carried out, planned on the same date, that works on the same equipment or on the other path of a service of this request | Computed | A search of change records by date and status, then a match on equipment and on each service's second path |
| CR-7: the working days from the day raised to the day of the planned start, against 5, or 10 at a core site | Computed | A working-day calendar. Exactly on the limit meets the rule |
| CR-8: the planned work and the rollback in minutes together, against the minutes from the planned start to the end of the window, and the minutes over | Computed | Two time differences and a sum. With no rollback time on the request it cannot be told |
| CR-9: the days of the work that fall in a freeze | Computed | The work's dates against each freeze, both end days included |
| For each of the five: the standing (met, not met, cannot be told) and a sentence, and one sentence that names the rules not met and those that cannot be told | Computed | A rule on each figure and its limit |
| For a request raised by a partner operator: no measure at all, and a sentence that says why | Computed | A rule on who raised the request |
| CR-1, CR-2, CR-4 and CR-6, left to reading: each rule's text, which document to read, the equipment at a core site, the services that lose their only path and the home and mobile lines on them | Joined, then Computed | The rules to the facts above, then two sums of lines |
| For CR-1 and CR-2: each equipment id a numbered step of the document names that the request does not, with the step's number and text, and whether it is one end of a link the request names | Computed | A letter-for-letter match of the ids in each numbered step against the request's ids and the inventory's link ends |

## What `get_change_request_as_raised` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request: id, summary, description, category, status, priority, impact, risk, the date raised, who raised it and in what role, the equipment and links by id, the planned and actual times | Raw | The change management record |
| The rollback time the request gives, what it says about a customer notice, the approvals with role, name and time, and the board's decision once recorded | Raw | The same record |
| The method of procedure and the rollback plan as text, each with its own id | Raw | The documents attached to the request |

## What `list_change_requests` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each change request that matches, as it was received, with its documents as text and the notices recorded as sent | Raw | Change management, searched by status, by equipment, by the date of the planned start and by words |
| The count of reviews and of notice drafts on file for each | Computed | A count in the draft store |
| The count, and a sentence that says what was looked for | Computed | A count over the search |

## What `get_equipment_served` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The equipment or link: its name, role, site, region and the equipment at its ends | Raw | The network inventory |
| The services that rest on it, each with whether it has a second path and through which link | Joined | Inventory to the service inventory, by the equipment's id |
| The business customers with their contracts, and the home and mobile lines it carries, with a sentence | Joined, then Computed | Services to the customer record, then two sums |

## What `get_change_rules` returns

This read is a document: the operator's change policy. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The nine rules CR-1 to CR-9 in order, each with its title, the rule as one sentence and its figure where it has one | Raw | The change policy in a document store or in change management |
| For each rule: whether the system measures it or it turns on reading the documents | Raw | The same policy, as your layer is built to measure it |
| For each rule: which way a value exactly on the limit falls | Raw | The same policy |
| What the rules are written for, and the sentence that a matter none of them speaks of is for the change manager | Raw | The same policy |
| The count of rules | Computed | A count over the policy |

## What the agent takes as given

The workflow measures nothing, and the change reader measures nothing. For CR-3, CR-5, CR-7, CR-8 and CR-9 each row is the system's sentence in full, and its mark follows the system's standing: cannot be told becomes not stated. For CR-4 it takes the system's word on which equipment stands at a core site, and reads the approvals as they stand. For CR-6 it takes the system's list of services that lose their only path. It takes the system's word that a request was raised by a partner operator. Code itself counts the numbered steps of the two documents, finds the rollback plan's time estimate in minutes, and compares the ids in each step with the ids the request names. The change reader reads the words: what a document leaves out or says other than the request, what each step that names other equipment does to it, what another change in the same window says, where the request plans a customer notice, and why the rules do not cover a request. Code holds each of its quotes to the records the graph read. Your layer returns the same figures, standings and lists. Where it does not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_change_review` stores nothing and answers with a reason when:

- a rule is left out or given more than once: the review holds one row for each of CR-1 to CR-9;
- a mark, a rule id or the proposal is not one of the fixed choices, or a row has no words for what the request shows;
- a finding's rule or kind is not one of the fixed choices;
- the system holds no such change request.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each review on the change request, with who wrote it, a time and a version number, and keeps earlier versions. It stores the rows in the order of the rules, whatever order they arrive in. The findings, each with its rule, its kind, what it says and the words of its records, and the notes for the change board are stored only when they are sent, so a review of the earlier shape is kept as it was. It leaves the status of the request as it was, approves and rejects nothing and moves no window. Choose where reviews live in your estate: a table beside change management, or a field of the request that only a draft may fill. The change board reads them with `list_change_reviews`. The board's decision is recorded with a separate change, `record_change_decision`, which needs a named member of the board and which the agent does not hold.

## What reaches the model

Two agent steps call the published change reader, which holds four reads: the request as it was raised, the change rules, the list of change requests and what rests on a piece of equipment. Its first message is one sentence with the request's id. Its second message is either one fixed sentence that asks for the word unchanged, or the first message, the faults code found in its answer and that answer. The system's measures, the windows, the freezes and the sentences about each rule are not sent to it, and none of its reads gives them. What rests on a piece of equipment gives business customers by name and contract, and lines as counts. No person's personal data is in what it reads.

## The largest piece of work

A change rule measures service over change management, the inventory and the change calendar: a working-day calendar, the window of each region set on the night of the work, the freeze days, and a search of every live change on the same date for the same equipment or the other path of a service. It rests on each service's first and second path being held in the inventory, so that how a service stands during the work can be worked out.
