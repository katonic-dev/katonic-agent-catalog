# Post-incident Review: what your systems must give

The simulated operator answers one read of an incident with the whole case: the bridge notes split into lines with ids, the outage counted, the tickets and alarms placed side by side, and one timeline already put in order from three kinds of record. A second read works out the waits between the steps of the review and marks each one as a gap or not. An incident management system does neither. The model agent of this workflow reads the records plainly, as they were recorded, with three more reads that work nothing out. This page lists what those reads return, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_incident` | Read | Incident management, with the bridge notes, the outage record, trouble ticketing, the alarm system, the alarm reference, the inventory and change management behind it |
| `get_incident_as_recorded` | Read | Incident management, with the bridge notes kept on the incident |
| `get_trouble_ticket_as_recorded` | Read | Trouble ticketing |
| `get_alarm` | Read | The alarm system |
| `get_outage` | Read | The outage record, with the inventory, the service inventory and the customer record behind it |
| `get_incident_gaps` | Read | Incident management and trouble ticketing, with a layer that works out the times of the steps and the waits between them |
| `get_review_format` | Read | A document store or knowledge source that holds the operator's review template |
| `save_incident_review` | Draft | A store for drafts that you choose. Incident management has no review draft of its own |

## What `get_incident` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The incident: id, name, status, priority, the times it was opened and closed, the restore time entered and who entered it, the ids of its outage, tickets, alarms and changes | Raw | The incident management record |
| The count of review drafts on file | Computed | A count in the draft store |
| The bridge notes as one text, each line starting with a time and a role | Raw | The notes typed on the incident call, kept on the incident |
| The bridge notes line by line, each with an id such as `INC-8001 note 4`, its full time, its role and its text | Computed | A split of the notes by line, with the date of the call set before each time |
| The outage: what it was, its start and end, its minutes, its equipment, the services that lost service and those that stayed up on a second path, whether it was planned and under which change | Raw | The outage record |
| For the outage: the equipment named with its name and role, and the services named with their name and kind | Joined | Outage to the inventory and the service inventory |
| For the outage: the business customers that lost service, their count, the home and mobile lines, whether it still lasts, with a sentence | Joined, then Computed | Services to the customer record, then a count and two sums |
| The tickets whole: notes with their authors, status history, and the cause and fix recorded on closing | Raw | Trouble ticketing, asked by the ids on the incident |
| The alarms, as the network sent them | Raw | The alarm system, asked by the ids on the incident |
| For each alarm: the name, role, site and region of what it is on | Joined | Alarm to inventory |
| For each alarm: whether the alarm reference holds its specific problem, with the layer, what it usually follows and the runbook, with a sentence | Joined | Alarm to the operator's alarm reference |
| For each alarm: the minutes it stayed raised, and how many times it fired, with a sentence | Computed | A time difference, and the alarm system's repeat count |
| For each alarm: whether it was raised while a change was being carried out on its own equipment, with the change's id | Computed | Alarm time against the actual start and end of each change on the same equipment |
| The changes linked to the incident, with a count and a sentence | Joined | Change management, asked by the ids on the incident |
| The timeline: every alarm raised and cleared, every status change of a ticket and every bridge note line, in one order, each with its place, time, kind, source id, role and words | Joined, then Computed | Three kinds of record merged, then sorted by time |
| The restore times: the time on the incident against the end of the outage, whether they agree, the minutes apart, with a sentence that chooses neither | Computed | A comparison of two records |

## What `get_incident_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The incident: id, name, status, priority, the times it was opened and closed, the restore time entered and who entered it, the ids of its outage, tickets, alarms and changes | Raw | The incident management record |
| The bridge notes as one text, each line starting with a time and a role | Raw | The notes typed on the incident call, kept on the incident |
| The bridge notes line by line, each with an id such as `INC-8001 note 4`, its full time, its role and its text | Computed | A split of the notes by line, with the date of the call set before each time |
| The date the read was made | Computed | The day the system answers |

## What `get_trouble_ticket_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The ticket as stored: its id, name, description, status, priority, the records it is about, its notes with their ids, authors and times, its status history, and for a closed ticket the cause and fix it recorded on closing | Raw | Trouble ticketing, by the ticket's id |

## What `get_alarm` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The alarm as the network sent it: its id, the equipment it is on, its specific problem and details, its severity, the times it was raised and cleared, and how many times it fired | Raw | The alarm system, by the alarm's id |

## What `get_outage` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The outage: what it was, its start and end, its minutes, its equipment, the services that lost service and those that stayed up on a second path, whether it was planned and under which change | Raw | The outage record |
| The equipment named with its name and role, and the services named with their name and kind | Joined | Outage to the inventory and the service inventory |
| The business customers that lost service, their count, the home and mobile lines, whether it still lasts, with a sentence | Joined, then Computed | Services to the customer record, then a count and two sums |

## What `get_incident_gaps` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The step "first alarm": the earliest alarm of the incident, with its time and id | Computed | The earliest raise time among the incident's alarms |
| The step "detection": the first ticket created, with its time and id | Computed | The earliest creation time among the incident's tickets |
| The step "first action": the first time a ticket of the incident was set to in progress | Computed | A search of the tickets' status histories. The bridge notes are not read for it |
| The step "restore": one time, or both times with their sources where the incident and the outage differ | Joined, then Computed | The incident record and the outage record, compared |
| The step "close": the time the incident was closed | Raw | The incident record |
| For a step with no recorded time: "cannot be told", with the reason in a sentence | Computed | A rule on which record is absent |
| The four waits (first alarm to detection, detection to first action, first action to restore, restore to close), each with its minutes and its two sources | Computed | Time differences between the steps |
| For the first two waits: whether each is longer than the limit of 30 minutes, with a sentence | Computed | A comparison with the limit of the review format. Exactly 30 is not a gap |
| For a wait that touches a restore timed two ways: the minutes by each record | Computed | Two time differences, neither chosen |
| The count of gaps, the waits that cannot be told, and a sentence | Computed | A count over the four waits |

## What `get_review_format` returns

This read is a document: the operator's template for a post-incident review. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The seven sections RV-1 to RV-7, each with its title and what it must hold | Raw | The review template in a document store |
| The three sentences the cause section may open with | Raw | The same template |
| The limit in minutes that makes a wait a gap | Raw | The same template |
| The count of sections, with a sentence on the limit | Computed | A count over the template |

## What the agent takes as given

The agent counts no minutes and orders nothing. The order of the timeline, the time of each step, every wait, whether a wait is a gap, the two restore times and the outage's customers and lines are the system's, and the code steps write every row and section from those fields and their sentences. The model reads the records, writes the cause, the decisions and the gaps in its own words, and quotes the records' words; code holds every quote, id and figure to the reads. Your layer returns the same figures and marks. Where it does not return the sentences, change the code steps that write the rows and sections to build them from the figures.

## What the save refuses

`save_incident_review` stores nothing and answers with a reason when:

- a row's mark, the cause statement, the proposal, or a finding's part or mark is not one of the fixed choices;
- section RV-1 or section RV-4 is empty, or a row has no words for what happened;
- the system holds no such incident.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each draft on the incident, with who wrote it, a time and a version number, and keeps earlier versions. It leaves the incident and its tickets as they were and sends the review to nobody. Choose where drafts live in your estate: a table beside incident management, or a document store the incident manager already uses. The desk reads them with `list_incident_reviews`.

## What reaches the model

Two agent steps call the model agent, the incident reader. Its message names the incident's id, and on a second reading it also holds the faults of its first answer and that answer. It reads with its own tools: the incident as recorded with its bridge note lines, each ticket with its notes and the cause and fix it recorded, the alarms, the outage with its services, business customers and counts of lines, and the waits. Notes and the outage can name business customers. The review sections and the save are not given to it.

## The largest piece of work

A timeline service over incident management, ticketing, alarms and the outage record: one ordered list of entries from three kinds of record, each with its source id, and the times of the review's steps with the waits between them. Splitting the bridge notes into lines with ids is a smaller piece, and needs the notes kept with a time and a role on each line.
