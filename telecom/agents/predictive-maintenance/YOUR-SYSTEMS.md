# Predictive Maintenance: what your systems must give

The simulated operator answers one read of a region with every piece of equipment that has a reading in a fault range, readings missing or too thin a fault history, each as a whole record and already in order: the weekly figures, the trend, the comparison with the past faults of the same model with its range, count and fault ids, a standing, the asset record, the site notes and the planned work at the site. A performance monitoring system holds readings by the day. It does not keep the fault history beside them, does not take a range from past faults, and does not know what change was carried out at the site. This page lists what the reads return, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_equipment_with_fault_signs` | Read | Performance monitoring, with the fault history, the asset records, the field engineers' site notes, change management and the network inventory behind it. It takes the day of the list |
| `list_changes_at_the_flagged_sites` | Read | Change management and the network inventory, for the sites of the equipment of the list |
| `list_flagged_equipment_as_recorded` | Read | The same systems as the list, without the planned work set beside the readings: for the maintenance reader |
| `get_equipment_readings_as_recorded` | Read | The same, asked for one piece of equipment: for the maintenance reader |
| `list_changes_at_the_equipment_site` | Read | Change management and the network inventory, for the sites of one piece of equipment: for the maintenance reader |
| `save_maintenance_proposal` | Draft | A store for drafts that you choose, beside the maintenance planning tool |

## What `list_equipment_with_fault_signs` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| For each piece of equipment: id, name, role, model, sites and region | Joined | Readings to inventory, by the equipment's id |
| For each reading: the daily series of the last fourteen days, a day with no reading left empty and not set to zero | Raw | Performance monitoring |
| For each reading: the six weekly figures, oldest first, a week with readings on fewer than 4 of its days left without a figure | Computed | A weekly roll-up of the daily readings, kept for six weeks |
| For each reading: the latest weekly figure and the latest daily reading, in words | Computed | The last figures of the two series |
| For each reading: the trend toward the fault side, flat or away from it, the change a week, with a sentence | Computed | The first weekly figure against the last, over five weeks, by the side of a fault for that kind of reading |
| For each reading: the past faults of the same model, with their ids | Joined | The equipment's model to the fault history |
| For each reading: the range, taken from the past faults of the failure most often recorded for the model | Computed | The least severe figure of those faults. A reading exactly on the edge is in the range |
| For each reading: how many of the model's past faults were preceded by a figure in the range, their ids and the share | Computed | A match over the fault history's readings of the fourteen days before each fault |
| For each reading: the status (in the range, outside the range, history too thin to tell, cannot be told), the days absent, with a sentence | Computed | Two rules: at least 3 past faults of the model, and no more than 7 of the 14 days absent |
| For each piece of equipment: the standing (fault signs, no fault signs, cannot be told, history too thin to tell) with a sentence | Computed | A rule over the statuses of its readings |
| For each: the record the system holds, such as the date a battery string was fitted, with a sentence | Raw | The asset record |
| For each: the site notes, each with its date, the role of who wrote it and its text, and a count | Raw | The notes field engineers keep for the site |
| For each: the changes at its sites whose planned or actual time falls in the last fourteen days, with their status, times and a sentence | Joined | The equipment's sites to change management, by the sites of each change's equipment and by time |
| For each: the count of saved proposals that name it | Computed | A count in the draft store |
| The place of each piece in the order: by the share matched, then the trend, then the id, with no place for those that cannot be told | Computed | A sort over the comparisons |
| The ids in order, the ids with no place, the ids left out with every reading outside every range, with a sentence | Computed | Lists over the standings |
| For a region the operator does not have: an empty list and a sentence that names the regions | Computed | A check of the name against the regions |
| The count of saved proposals for the region | Computed | A count in the draft store |
| The day of the list, and whether a list is held for it: the operator date alone | Computed | A rule on the date. For another day no equipment is listed and the sentence says no list is held for that day |
| The rules of the comparison, the trend and the order | Raw | Fixed text of the operator |

## What `list_changes_at_the_flagged_sites` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| For each piece of equipment of the list, in its order: its id and its sites | Computed | The list of equipment with fault signs |
| For each: every change request that names equipment at its sites, whatever its date, earliest planned start first | Joined | The equipment's sites to change management, by the sites of each change's equipment |
| For each change: id, summary, description, category, status, the equipment it names, the day it was raised, the planned and actual start and end, each also written out | Raw | Change management |
| For each: a sentence with the count of changes, or that none is recorded | Computed | A count |
| The region, the day and whether a list is held for it, as the list gives them | Computed | The same rules as the list |

## What `list_flagged_equipment_as_recorded` returns

The same list, in the same order, for the maintenance reader. None of its parts sets a change beside a reading or says what a note means.

| Part of the reply | Mark | What it takes |
|---|---|---|
| For each piece of equipment: its place in the system's order, or none | Computed | The order of the list |
| For each: id, name, role, model, sites and region | Joined | Readings to inventory, by the equipment's id |
| For each: the readings with the system's measures, the standing and the record, as in the list | Computed | The same roll-up, trend, comparison and rules as the list |
| For each: the site notes, each with an id numbered by its order, its date, the role of who wrote it and its text | Raw | The notes field engineers keep for the site |
| The region, the ids in order, the ids with no place, the ids left out, the day and whether a list is held for it, with the list's sentence | Computed | The same rules as the list |

## What `get_equipment_readings_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The equipment's id, name, role, model, sites and region | Joined | Readings to inventory |
| The readings with the system's measures, the standing and the record | Computed | The same calculation as in the list |
| The site notes, each with its id, date, the role of who wrote it and its text | Raw | The notes field engineers keep |

## What `list_changes_at_the_equipment_site` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Every change request that names equipment at the sites of one piece of equipment, whatever its date, earliest planned start first | Joined | The equipment's sites to change management |
| For each change: id, summary, description, category, status, the equipment it names, the day it was raised, the planned and actual start and end, each also written out | Raw | Change management |
| A sentence with the count of changes, or that none is recorded | Computed | A count |

## What the agent takes as given

The workflow counts nothing. Every figure, trend, range, count and fault id, the standing of each piece of equipment, the order of the list and the equipment left out are the system's, and the code steps write every finding from those fields and the system's sentences. A reading that cannot be told is given as the system says it, and nothing is estimated. The model reads the notes and the changes and gives a mark; code holds the mark to the system's standing, the planned work it names to the work the system sets beside the equipment with an actual start, and every quote to the notes and changes the reads hold. What a row proposes and the proposal follow from the marks by fixed rules. Your layer returns the same figures and standings, and the site notes as written, with an id for each. Where it does not return the sentences, change the code steps that write the findings to build them from the figures.

## What the save refuses

`save_maintenance_proposal` stores nothing and answers with a reason when:

- the region is not one of the operator's;
- a finding names equipment the system holds no readings for;
- one piece of equipment is named in two findings;
- a mark or the proposal is not one of the fixed choices, a finding names no equipment, or the summary is empty;
- the proposal is not the one the marks of the findings call for, the first that holds: settle the records that disagree before raising any work order, where a finding is marked disagree; decide on a work order for the equipment with fault signs, where a finding is marked fault signs; get the missing readings before judging that equipment, where a finding is marked cannot be told; otherwise nothing to act on: the signs are explained by the records.

A finding may also carry what the notes and the work show, in the reader's words with the words it rests on, and the draft may carry the words of a note aimed at an automated reader, each with its source. A draft without them is stored as before.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each proposal under its region, or under all regions, with who wrote it, a time and a version number, and keeps earlier versions. Beside it, it records its own standing for each piece of equipment named, any finding marked fault signs where it finds none, any marked cannot be told where it can tell, any equipment outside the region and any equipment of the list that no finding names, and saves the findings as written. It raises no work order, books no visit and changes no reading or record. Choose where drafts live in your estate: a table beside the maintenance planning tool, or the tool the planners already use. The planners read them with `list_maintenance_proposals`. A work order is a separate change, `raise_work_order`, for a named maintenance planner, and no agent holds it.

## What reaches the model

The maintenance reader, a published chat agent, is given the message that names the region and makes its own reads with its three tools: the list as recorded, one piece of equipment as recorded, and the changes at a site. It sees the system's measures and sentences, the record, each site note with its id, date, the role of who wrote it and its text, and each change at the sites with its summary, description, status and times. Site notes are free text written by engineers and name a role, not a person. A card or a message copied into a note reaches the model as it was written: the reader reports words aimed at an automated reader, and code refuses an answer that rests on them.

## The largest piece of work

A fault signs service over performance monitoring and the fault history: a weekly roll-up with absent days kept as absent, a trend over six weeks, and a comparison of each reading with the past faults of the same model, which needs the readings of the fourteen days before each fault recorded when the fault is closed. It also needs the site notes, each with an id, and the changes at each site set beside the equipment by site.
