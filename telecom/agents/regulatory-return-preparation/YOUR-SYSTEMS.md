# Regulatory Return Preparation: what your systems must give

The simulated operator answers one read of a return with every item of the regulator's format already worked out: the counts, the percentages and the averages of a quarter, the figures again without each outage's tickets, the measure of a major outage, and the notes of every ticket linked to an outage. Ticketing, care, the customer record and performance management each hold only their own rows. None of them works out a return. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_return_format` | Read | GRC and obligations register, with the register of returns owed and the regulator's reporting formats |
| `get_return_data` | Read | A return calculation over extracts of trouble ticketing, fault and outage management, complaints handling, the CRM contact history and performance management |
| `list_return_outages_as_recorded` | Read | Fault and outage management and trouble ticketing, asked by the outages of the return, with change management asked by their equipment and time |
| `save_regulatory_return` | Draft | A store for drafts that you choose, kept on the return |

The graph holds `get_return_format`, `get_return_data`, `list_return_outages_as_recorded` and `save_regulatory_return`. The return reader, the model agent, holds the two reads of the return and the read of the outages as recorded.

## What `get_return_format` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The return: id, kind (the quarter's quality of service return or the report of one outage), title, the quarter or the outage, the obligation that asks for it, its status | Raw | The register of returns owed |
| The date or time it is due | Computed | The obligation's rule: 60 days after the quarter's end, or 24 hours after the outage's start |
| The due date written out, the days from the operator date, and a sentence | Computed | A count of calendar days |
| The count of drafts on file | Computed | A count in the draft store |
| The format: its id, title, and each item with its id, what it asks in one sentence and its kind (a figure, a text or a rule) | Raw | The regulator's format, held as numbered items |
| A sentence on what the format leaves undefined, and the count of items | Raw | The format as kept, and a count |

## What `get_return_data` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The return, its due date with the days, and the format's id, title and sentence | Joined, then Computed | As `get_return_format` gives them |
| For every item: a standing (worked out, cannot be told, two records disagree, not recorded, a rule), the figure, the figure as it goes into the return, the working in a sentence and the records it rests on | Computed | Written by the calculation for each item |
| The quarter, its first and last day | Raw | The return |
| Faults reported in the quarter | Computed | A count over an extract of every fault ticket of the quarter |
| Faults repaired within 2 working days, as a count and a percentage to two decimals | Computed | Report day to repair day for each ticket, on a working-day calendar without Saturdays, Sundays and public holidays. Exactly 2 working days is within |
| The average time to repair, in hours to one decimal | Computed | The time from report to repair for each ticket, then an average |
| For each of those three: the figure again without the tickets of each outage they are linked to, with the count left out | Joined, then Computed | Tickets to outages by the link on the ticket, then the same counts again |
| Complaints received: the care system's count and the contact history's count side by side, with neither chosen | Joined, then Computed | A count over complaints handling and a count of contacts marked as a complaint in the CRM |
| Complaints given a final response within 30 days, as a count and a percentage | Computed | Day received to day of final response for each complaint. Day 30 is within |
| Call set-up success: cannot be told, with each region whose daily readings are absent, the first and last day and the count of days | Computed | Daily call attempts and calls connected by region from performance management, then a search for absent days |
| Significant degradation events: cannot be told, because the format does not define the term | Computed | A standing held against the format item. No count is made |
| The rule on planned work: whether any ticket is linked to an outage recorded as planned, and which linked outages are recorded as unplanned | Joined, then Computed | Tickets to outages, then a rule on how each outage is recorded |
| A sentence for the whole return, naming every item not worked out | Computed | Written from the standings |
| For an outage report, the measure of a major outage: the lines out at the peak and the minutes, each against its limit, whether each meets it, and a sentence | Computed | A comparison of the outage record with the format's limits. Exactly on a limit meets it |
| For an outage report, the time the report is due, or that no report is due | Computed | The outage's start plus 24 hours, or the measure |
| For an outage report: start, end and minutes, the lines out at the peak and the regions, the cause or that none is recorded, whether calls to the emergency number were affected, whether it is recorded as planned and by whom | Raw | The outage record of fault and outage management |
| For each outage the return rests on: its record, how it is recorded, and how many tickets of the quarter are linked to it | Joined | Outage record to the quarter's extract of tickets |
| For each such outage: the notes of every linked ticket the ticketing system still holds whole, word for word, with the author and the time | Joined | Outage to tickets to their notes, by the link on each ticket |

## What `list_return_outages_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The return's id, kind and title | Raw | The register of returns owed |
| The outages the return rests on: for the quarter's return those its tickets are linked to, for the report of an outage that one | Joined | The return to the outage, or the quarter's extract of tickets to their outages |
| For each outage: id, description, equipment, regions, start and end, whether it was recorded as planned or unplanned and by whom, and the change it names, if any | Raw | The outage record of fault and outage management |
| For each outage: the start and the end written out | Computed | A date written as words |
| For each outage: each ticket linked to it, with its notes word for word, each with its id, author, time and text | Joined | Outage to tickets by the link on each ticket, then the ticketing system's notes |
| For each outage: the change records that name its equipment and whose planned or carried out time falls between 24 hours before its start and its end, each with summary, description, category, status, equipment, expected effect on service, customer notice, decision and times | Joined, then Computed | Change management asked by the outage's equipment, then a comparison of times |

It gives no figure of the return, no measure of a major outage and no reading of whether an outage belongs in the return: that is the reader's reading.

## What the agent takes as given

The agent adds up nothing and counts no day. Every count, percentage, average, figure without an outage's tickets, standing and measure is the system's, and code writes each row of the return from the figure as it goes into the return and the system's working sentence, word for word. The model reads only the notes and the change records. Your layer returns the same figures and standings, and the rule of what is within a limit must be the same: exactly 2 working days, day 30, exactly 10,000 lines and exactly 60 minutes. Where you do not return the working sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_regulatory_return` stores nothing and answers with a reason when:

- the system holds no such return;
- the draft holds no row, or a mark or the proposal is not one of the fixed choices;
- a row names an item that is neither in the format nor an outage or ticket the return rests on;
- an item of the format is left out or given twice;
- the proposal says no report is due and the draft holds any row other than the one for RF-11;
- the proposal says no report is due and the return is not an outage report, or the outage is major by the system's measure;
- a row marked filled is for an item the system says cannot be told;
- the row for RF-11 says not major where the measure says major, or the other way round.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each draft on the return, with who wrote it, a time and a version number, and keeps earlier versions. It leaves the return's status as it was: a draft submits nothing. Choose where drafts live in your estate: a table beside the register of returns owed, or a record of your GRC tool that only a draft may fill. The compliance officer reads them with `list_regulatory_returns`. The submission is `submit_regulatory_return`, a change that is not one of the agent's operations. In the workflow it is a step after an Approve step: the compliance officer approves, and the step records the return as submitted with the version of the saved draft and the officer's name. It is refused when the return is already submitted, when no draft has that version, or when that draft says no report is due. Nothing is sent to any regulator by the simulated operator.

## What reaches the model

Two agent steps call the return reader. Its task names the return. It reads the format, and the outages the return rests on as recorded: for each outage its times, equipment and regions, whether it is recorded as planned or unplanned, the notes of its tickets, each with its id, author, time and whole text, and the change records on its equipment close to its time. It also holds the read of the figures, for a question afterwards. The notes and change records are staff records on faults and work, each with its author or approver by role. No customer's data is sent.

## The largest piece of work

A quarter-end return service: extracts of every fault ticket with its report time, repair time and outage link, of every complaint with its final response date, of the contacts marked as a complaint, and of the daily performance readings of each region, with a working-day calendar that holds the public holidays and the calculations of every item. The measure of a major outage from the outage record is a second, smaller piece.
