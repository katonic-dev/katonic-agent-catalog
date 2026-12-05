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
| `save_ticket_enrichment` | Draft | A store for drafts that you choose. A ticketing system has no enrichment draft of its own |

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

## What the agent takes as given

The agent adds up nothing and counts no time. Every count, every number of minutes or hours, every place of an alarm and every standing of a service in its reply is the system's. Most parts of the read also carry a sentence written by the system, and the reply is written from those sentences. Your layer returns the same figures and marks. Where you do not return the sentences, change the code step that writes the reply to build them from the figures.

## What the save refuses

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

One step calls the model. It is given the ticket's id and the ticket's notes, each with its id, its author and its text, and nothing else. The alarms, the changes, the services and the customers are not sent to it.

## The largest piece of work

A correlation read across ticketing, alarms, inventory and change management: placing every alarm of a time window against the topology, and giving each service that rests on the equipment a standing with its proof. The match of similar past tickets is a second, smaller piece.
