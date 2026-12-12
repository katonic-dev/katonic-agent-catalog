# Service Level Report: what your systems must give

The simulated operator answers one read of a contract's month with the tickets and outages of its service, already gathered, clipped to the month and measured against SL-1 to SL-4, and a second read measures again with named outages left out. A ticketing system and an outage log do not. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_contract_service_levels` | Read | Contract management for business customers, with the notice terms change management holds |
| `get_service_level_month` | Read | Trouble ticketing and the outage records of service assurance, with the contract register |
| `get_contract_as_recorded` | Read | Contract management for business customers: the contract and its terms as stored |
| `get_service_level_month_as_recorded` | Read | The outage records of service assurance and trouble ticketing, asked by the contract's service and the month |
| `get_trouble_ticket_as_recorded` | Read | Trouble ticketing: the ticket and its notes as recorded |
| `measure_service_levels_with_exclusions` | Read | A service level measurement service over the outage records |
| `save_service_level_report` | Draft | A store for drafts that you choose, beside the contract register |

The graph holds `get_contract_service_levels`, `get_service_level_month`, `measure_service_levels_with_exclusions` and `save_service_level_report`. The service level reader, the model agent, holds the three plain reads. Each gives records as they are, with no measure, standing, count of days or sentence of the system, so they are reads your systems already answer.

## What `get_contract_service_levels` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The contract: id, the customer by id and name, the service by id, the service level bought, the start date, the term, the service manager, where the report goes | Raw | The contract's record |
| The reports recorded as sent, each with the month, the version, who sent it and the day | Raw | A log of reports kept with the contract |
| The service levels `SL-1` to `SL-6`, each with its id, title, text word for word, figure, and whether it is a target or an exclusion | Raw | The contract's terms, kept as numbered records with their figures |
| The count of saved reports on file | Computed | A count in the draft store |
| The contract's notice term as the change system holds it | Joined | Contract to change management's notice terms, by the contract's id |
| Whether the notice term's days agree with the days of `SL-5`, with a sentence | Computed | A comparison of two figures |

## What `get_service_level_month` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The contract, the customer, the service, the month in figures and in words, the operator date | Raw | The contract's record and the request |
| Whether the month is complete, or the sentence that says why nothing is measured | Computed | The month against today and against the contract's start |
| The count of saved reports for that month | Computed | A count in the draft store |
| The tickets of the service raised in the month: id, name, description, status, creation and resolution times | Joined | Ticketing, asked by the service's id and a creation time in the month |
| For each ticket: whether the customer raised it | Computed | The ticket's related party against the contract's customer |
| For each ticket: its notes, each with its id, its author's role, its time and its text | Raw | The ticketing system's notes |
| For each ticket: the first response, with its time, who gave it and how | Raw | A first response recorded on each ticket. Many ticketing systems do not keep it as a field |
| For each ticket: the minutes to the first response, with a sentence | Computed | A time difference |
| The outages of the service that overlap the month, in order and numbered, each with id, description, start, end, minutes, whether planned, and the equipment | Joined | Outage records, asked by the service and by time |
| For each outage: the minutes inside the month | Computed | The outage clipped to the month's first and last minute |
| For each outage: the tickets raised during it | Computed | Ticket creation times inside the outage's window |
| For planned work: the day the notice was sent to the customer and how | Raw | A record of the notice, on the outage or the change behind it |
| For planned work: the days between the notice and the start, set beside the 10 days of `SL-5`, with a sentence | Computed | A date difference and a comparison. Exactly 10 is in time |
| The minutes of the month | Computed | Days of the month times 1,440 |
| `SL-1`: availability to three decimals with its working and its standing, every outage counted | Computed | Minutes of the month less outage minutes, over the minutes of the month, a half rounded up, set beside 99.900 percent |
| `SL-2`: each outage's minutes, the longest, those over 240 minutes, the standing | Computed | A comparison of each outage with 240 minutes |
| `SL-3`: each customer ticket's minutes to first response, those over 30, the standing, or cannot be told where no first response is recorded | Computed | A comparison of each first response with 30 minutes |
| `SL-4`: the day the report is due, the record of its sending, the standing | Joined, then Computed | The contract's log of reports sent, then the last day of the month after set beside the day sent and today |
| The month's sentence, with each target's standing | Computed | Over the parts above |

## What `get_contract_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The contract as stored: its id, the customer by id and name, the service by id, the service level bought, the start date, the term, the service manager, where the report goes, and the terms `SL-1` to `SL-6`, each with its id, title, text word for word, figure and whether it is a target or an exclusion | Raw | Contract management, by the contract's id |

## What `get_service_level_month_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The contract, the service, the month in figures and in words, the operator date | Raw | The contract's record and the request |
| Whether the month is complete, or the sentence that says why nothing is given | Computed | The month against today and against the contract's start |
| The outages of the service that overlap the month, in order, each with its id, description, start, end, minutes in the month and whether planned | Joined | Outage records, asked by the service and by time |
| For each outage: the ids of the tickets raised while it lasted | Computed | Ticket creation times inside the outage's window |
| For planned work: the day the notice was sent to the customer and how | Raw | A record of the notice, on the outage or the change behind it |
| The tickets of the service raised in the month, each with its id, name, status and creation time | Joined | Ticketing, asked by the service's id and a creation time in the month |

It gives no note, no first response, no measure, no standing and no count of days.

## What `get_trouble_ticket_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The ticket as stored: its id, name, description, status, severity, priority, the service it names, who reported it, its notes with their ids, authors and times, and its status history | Raw | Trouble ticketing, by the ticket's id |

## What `measure_service_levels_with_exclusions` returns

It is sent as a POST because it takes a list. It reads only and saves nothing.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The contract, the month and the exclusions as sent | Raw | The request |
| The first measure of `SL-1` and `SL-2`, every outage counted | Computed | As in the read of the month |
| `SL-1` with the exclusions: the outage minutes counted, the outages counted and those left out with their term, the availability with its working, the standing | Computed | The same sum with the named outages taken out |
| `SL-2` with the exclusions: the minutes of each outage that counts, the longest, those over 240 minutes, the standing | Computed | The same comparison over the outages that count |
| A sentence with both measures | Computed | Over the parts above |

## What the agent takes as given

The agent counts no minutes and no days. The availability, the minutes of every outage and every first response, the notice days against `SL-5`, and the standing of every target are the system's, and the code steps copy its sentences into the rows. Planned work is settled by the system's count of the notice days and never put to the model. The second measure also checks each exclusion against the records before it measures: `SL-5` only for planned work with notice at least 10 days ahead, `SL-6` never for planned work. Your layer returns the same figures and checks. Where you do not return the sentences, change the code steps that write the report and the reply to build them from the figures.

## What the save refuses

`save_service_level_report` stores nothing and answers with a reason when:

- a mark, a term or the proposal is not one of the fixed choices, or the month cannot be read;
- the month is not complete on the operator date, or ends before the contract started;
- the targets do not hold `SL-1` to `SL-4` each once;
- an outage of the month has no row or two, or a row names an outage that is not one of the month;
- an outage marked excluded names no term;
- `SL-5` is named for an outage that was not planned, or whose notice came fewer than 10 days before the start, or has no notice recorded;
- `SL-6` is named for planned work;
- a target's mark is not the standing the system works out with those exclusions;
- the system holds no such contract.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each report on the contract, under its month, with who wrote it, a time and a version number, and keeps earlier versions. It adds both of its measures to the draft as it saves it. It sends nothing and works out no service credit. Choose where drafts live in your estate: a table beside the contract register, keyed by the contract and the month. The desk reads them with `list_business_drafts`, given the contract and the month. After the save the workflow waits at an approval step for the service manager of the contract. Only on an approval does a later step call `send_service_level_report`, which records the version sent, by whom and the day, so that `SL-4` counts it. On a decline nothing is recorded and the draft stays on file.

## What reaches the model

The service level reader is handed one message: the contract's id and the month in words. It reads the contract and the month as they were recorded, and each ticket of the month as it was recorded, with the three plain reads. It is not given the first responses, the measures, the standings or the notice days: code writes those from the graph's own reads. The ticket notes are personal data where they name people: in the simulated operator some notes name a customer's staff, and one holds a customer's email pasted as received. A note can hold words aimed at an automated reader; the reader reports them and follows none of them, and code holds it to that. Its answer reaches the code steps, which hold every quote to the notes of the graph's own read of the month.

## The largest piece of work

A service level measurement service: joining the tickets and outages of a contract's service to the month by time, clipping outage minutes to the month, counting the minutes to each first response and the days of each notice, working out availability to three decimals, and measuring again on request with named outages left out. It needs the first response and the notice to the customer recorded as fields, not only in free text.
