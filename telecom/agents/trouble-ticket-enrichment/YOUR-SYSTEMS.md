# Trouble Ticket Enrichment: what your systems must give

The simulated operator answers one read of a ticket with the whole case, already joined and measured. A ticketing system does not. This page lists what that read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_trouble_ticket` | Read | Trouble ticketing, with fault and alarm management, the network and service inventory and change management behind it |
| `get_trouble_ticket_as_recorded` | Read | Trouble ticketing: the ticket and its notes as recorded, and for a closed ticket its recorded cause and fix |
| `list_alarms_as_raised` | Read | Fault and alarm management, asked by equipment, link or site and by time |
| `get_alarm` | Read | Fault and alarm management: one alarm as the network sent it |
| `list_changes_on_equipment` | Read | Change management, asked by equipment |
| `get_equipment_as_recorded` | Read | The network and service inventory: the equipment and the services whose path holds it |
| `list_trouble_tickets` | Read | Trouble ticketing, asked by equipment, service, status or words |
| `count_time_between` | Read | A small function of your layer: the minutes and whole hours between two times |
| `save_ticket_enrichment` | Draft | A store for drafts that you choose. A ticketing system has no enrichment draft of its own |

The graph holds `get_trouble_ticket` and `save_ticket_enrichment`. The ticket reader, the model agent, holds the seven plain reads. Each gives records as they are, with no placing, standing or sentence of the system, so most of them are reads your systems already answer.

## What `get_trouble_ticket` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The ticket: id, name, status, severity, creation date, the equipment, service and site it names, its notes | Raw | The ticketing system's own record |
| Whether the ticket is open | Computed | A rule on the status |
| The count of enrichment drafts on file | Computed | A count in the draft store |
| The equipment the ticket names, each with its name, role, site and region | Joined | Ticket to inventory, by the equipment's id |
| The service the ticket names, with its path as equipment and links | Joined | Ticket to service inventory, by the service's id |
| The equipment the ticket is about, where it names only a service: every piece of equipment and link on that service's path | Computed | A walk of the service's path in the inventory |
| The window: 120 minutes before the ticket was created to 60 minutes after, with a sentence | Computed | A rule on the creation time |
| Every alarm of the whole network raised in the window, as the network sent it | Raw | The alarm system, asked by time |
| For each alarm: the name, role, site and region of what it is on | Joined | Alarm to inventory |
| For each alarm: whether the alarm reference holds its specific problem, with the layer, what it usually follows and the runbook | Joined | Alarm to the operator's alarm reference |
| For each alarm: where it sits against the ticket's equipment (on it, at an end of its link, downstream, at the same site, elsewhere), with a sentence | Computed | Placement by the topology: the ends of a link, what loses every way to the core when the equipment fails, shared sites |
| For each alarm: whether it was raised while a change was being carried out on its own equipment, with the change's id | Computed | Alarm time against the actual start and end of each change on the same equipment |
| For each alarm: the minutes it stayed raised, the minutes from the ticket's creation, the minutes after the first alarm on the ticket's equipment, and how many times it fired | Computed | Time differences, and the alarm system's repeat count |
| The alarm figures: the count in the window, the ids by place, the first alarm on the ticket's equipment, the alarms in planned work, the alarms not in the reference, with a sentence | Computed | Counts and an ordering over the placed alarms |
| The site check: the site the ticket names against the sites of the alarms on its equipment, as agree, disagree or cannot be told | Computed | A comparison of two records. The system does not say which is right |
| The changes carried out on the same equipment in the seven days before, each with the whole hours before the first alarm | Joined, then Computed | Change management, asked by equipment and time, then a time difference |
| The changes approved and not carried out on the same equipment | Joined | Change management, asked by equipment and status |
| Every service that rests on the equipment, with its customer, contract and counts of home and mobile lines | Joined | Topology to service inventory to the customer record |
| For each of those services, one of four standings (affected, checked and nothing found, changed in the window for another reason, not checked) with its proof and a sentence | Computed | For each service: alarms that name it, outages that name it, open tickets that name it, planned work on its path, and whether a monitor watches it |
| The other open tickets that name the same equipment or a service that rests on it | Joined | Ticketing, asked by the ids worked out above |
| Up to five similar closed tickets, matched on the equipment's model and the alarm's probable cause, each with its recorded cause and fix | Computed | A match over closed tickets. It needs the model and the probable cause recorded when a ticket is closed |

## What `get_trouble_ticket_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The ticket as stored: its id, name, description, status, severity, priority, the equipment or service it names, the site it names where it names one, who reported it, its notes with their ids, authors and times, its status history, and for a closed ticket the cause and fix it recorded on closing | Raw | Trouble ticketing, by the ticket's id |

## What `list_alarms_as_raised` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The alarms raised on a piece of equipment, a link or the equipment of a site between two times, oldest first, each as the network sent it | Raw | The alarm system, asked by the alarmed object or the site and by time |
| A sentence that says what was asked and how many alarms were found | Computed | A count of the list |

## What `get_alarm` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The alarm as the network sent it: its id, the equipment it is on, its specific problem and details, its severity, the times it was raised and cleared, and how many times it fired | Raw | The alarm system, by the alarm's id |

## What `list_changes_on_equipment` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Every change request that names the equipment or the link, each with its summary, status, planned times and actual start and end where it has them | Raw | Change management, asked by equipment |

## What `get_equipment_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The equipment or the link as the inventory records it: its name, role, model, site and region, and the ends of a link | Raw | The network inventory, by the equipment's id |
| The services whose path holds it, each with its kind, its customer by name and id or its counts of home and mobile lines, and its path | Joined | The service inventory and the customer record, by the equipment's id on each path |

## What `list_trouble_tickets` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The tickets that match the status, the equipment or service named, or the words asked for, each as stored with its notes and, for a closed ticket, its recorded cause and fix | Raw | Trouble ticketing, asked by status, by entity and by words |
| Whether each ticket is open | Computed | A rule on the status |

## What `count_time_between` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The minutes and the whole hours from one time to another, with a sentence | Computed | A time difference |

## What the agent takes as given

The agent adds up nothing, and the reader asks for a time between two times through the read that counts it. Every count, every number of minutes or hours, every place of an alarm and every standing of a service in its reply is the system's. Most parts of the read also carry a sentence written by the system, and the reply is written from those sentences. Your layer returns the same figures and marks. Where you do not return the sentences, change the code step that writes the reply to build them from the figures.

## What the save refuses

The save also takes the reader's points, each with its kind, what it says, the ids of its records and the words it quotes, and the notes on words aimed at an automated reader. Both are optional, and are stored as they are sent.

`save_ticket_enrichment` stores nothing and answers with a reason when:

- a mark is not one of the fixed choices;
- the proposal is not one the read of the ticket supports: settle the site, only where the ticket and the alarms disagree; decide on a test, only where no alarm is on the ticket's equipment; check a change, a past ticket or the first alarm, only one the read returned, with its hours or its time as the read gives them;
- an id in the four groups is not a service or business customer the read of the ticket returned;
- one id is in two groups;
- the system holds no such ticket.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each draft on the ticket, with who wrote it, a time and a version number, and keeps earlier versions. It leaves the ticket's status and notes as they were. Choose where drafts live in your estate: a table beside the ticketing system, or a field of the ticket that only a draft may fill. The desk reads them with `list_ticket_enrichments`. Adding the summary to the ticket is a change that waits for approval: the workflow's approval step goes to the engineer who owns the ticket, and only after an approval does `add_trouble_ticket_note` add the note, in the name of the person who approved. It is called with the version of the saved draft and no text, and the system writes the note from the summary it holds for that version, word for word, under a line that says which version of whose draft it is and who accepted it. It refuses a version no saved draft of the ticket has. Your ticketing system's own note or work log takes the note; the layer between it and the workflow reads the summary from the draft store by its version. The agent does not hold that operation.

## What reaches the model

The ticket reader is handed the ticket's id, and reads what it chooses through its seven plain reads: the ticket and its notes as recorded, the alarms on a piece of equipment, a link or a site, one alarm, the changes that name a piece of equipment, the inventory record of a piece of equipment with the services whose path holds it and their customers, other tickets, and the time between two times. It is not given the system's placing of the alarms, the standings of the services or the system's sentences: code writes those from the read of the ticket. A customer's name and the words a caller gave reach the model where a ticket or the inventory holds them. Choose a model and a guardrail profile that your rules allow for that.

## The largest piece of work

A correlation read across ticketing, alarms, inventory and change management: placing every alarm of a time window against the topology, and giving each service that rests on the equipment a standing with its proof. The match of similar past tickets is a second, smaller piece.
