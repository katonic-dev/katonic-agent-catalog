# Complaint Handling: what your systems must give

The simulated operator answers one read of a complaint with the whole case: the complaint as logged, the customer, the account and the line, every contact of the last 180 days, the earlier complaints, and every date the complaints code sets, already counted in working days and calendar days with a status and a sentence. A complaints log does not. It holds the complaint and perhaps the day it was acknowledged, while the customer and the contacts sit in the CRM, and nothing counts working days over the public holidays. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_complaint` | Read | The complaints log or case management, with the CRM's customer, account, line and contact history behind it, and a working-day calendar |
| `get_complaint_as_received` | Read | The complaints log's record as logged, with the customer's name from the CRM |
| `list_complaint_contacts` | Read | The CRM's contact history of the complaint's account |
| `list_complaint_bills` | Read | Rating and billing, the bills the complaint names with their lines |
| `get_complaints_code` | Read | The operator's complaints code and its public holidays, kept as a document or in a GRC and obligations register |
| `calculate_complaint_deadlines` | Read | The same working-day calendar and deadline service that works out the dates of `get_complaint` |
| `save_complaint_response` | Draft | A store for drafts that you choose. A complaints log has no draft response of its own |

## What `get_complaint` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The complaint: id, status, customer, account and line by id, who made it, the channel, the day received, the matter in the log's words | Raw | The complaints log's record |
| The customer's text as written, and the bills it concerns by id | Raw | The same record |
| The day acknowledged and the day of the final response, where there are any | Raw | The same record |
| The outside body, its date and reference, where the complaint is with the ombudsman or the regulator, with a sentence | Raw | The same record, with a fixed wording |
| Further letters, the responses sent and what a complaints officer decided to give | Raw | The same record |
| The count of draft responses on file | Computed | A count in the draft store |
| The customer, the account and the line, as the customer system holds them, with the count of lines and a sentence naming who made it | Joined | Complaint to the CRM by the customer, account and line ids |
| The customer's marker: whether the customer record says the customer is recorded as vulnerable, the day it was recorded, the role that recorded it, and a sentence. It carries no reason | Joined | Complaint to the CRM's customer record, where care staff keep the marker by the operator's procedure for vulnerable customers |
| Every contact on the account in the 180 days to the operator date, each whole, oldest first, with a count and a sentence | Joined, then Computed | Account to the contact history, filtered by date |
| Earlier complaints by the same customer, in short | Joined, then Computed | The complaints log, by customer, ordered by the day received |
| A sentence on the bills the complaint concerns | Computed | A wording of the ids |
| The acknowledgement: the last day, 2 working days after the day received, the working days elapsed, left or over, the public holidays passed over by name, a status and a sentence | Computed | A working-day calendar with the public holidays, and the operator date |
| The final response: the last day, 30 days after the day received, the days elapsed, left or over, a status and a sentence | Computed | A calendar-day count and the operator date |
| The ombudsman: the first day the customer may go, whether that day has come, and a sentence | Computed | A rule on the day received and the day of the final response |
| The operator date, and a sentence on how the days are counted | Raw | The system's date and a fixed text |

## What `get_complaint_as_received` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The complaint: id, status, the channel, who made it as the record gives it, the day received, the day acknowledged and the day of the final response where there are any, the account and the line by id, the matter in the log's words | Raw | The complaints log's record |
| The customer's text as written, any further letters, and the bills it concerns by id | Raw | The same record |
| The outside body where the record names one, or the words none named | Raw | The same record, with a fixed wording |
| The customer's id and name | Joined | Complaint to the CRM's customer record |
| A sentence on the complaint as received | Computed | A sentence from the fields above |

## What `list_complaint_contacts` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each contact on the complaint's account in the 180 days to the operator date: id, date, channel, line, the role of who wrote it and the note as written | Joined, then Computed | Complaint to the CRM's contact history of its account, filtered by date |
| A sentence, and an empty list with a sentence where the account is not held | Computed | A count and a fixed wording |

## What `list_complaint_bills` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each bill the complaint names: id, account, bill date and its lines with description and amount, with a sentence | Joined | Complaint to the billing system's bills by id |
| A sentence where a bill named is not held, or where the complaint names none | Computed | A fixed wording |

## What `get_complaints_code` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each clause: id, title, the clause as written, how it is judged | Raw | The complaints code, as a document or numbered clauses |
| The limit of a clause as a figure, and which way a value exactly on the limit falls | Raw | The same clause, with the figure kept as a field |
| The five categories of complaint | Raw | The same code |
| The public holidays, each with its name, day of the year and dates in this year and the next | Raw | The operator's holiday calendar |
| What a working day is, who the code is written for, and what the code does not speak of | Raw | Fixed texts kept with the code |

## What `calculate_complaint_deadlines` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| For a day received that is sent, and the day acknowledged and the day of the final response where they are sent: the acknowledgement, the final response and the ombudsman, each with its last or first day, the days elapsed, left or over, the public holidays passed over by name, a status and a sentence | Computed | The working-day calendar with the public holidays, and the operator date |

## What the agent takes as given

The agent counts no day and marks no date. Every last day, every count of working days or calendar days, every holiday passed over and every status (in time, not yet due, due today, late) is the system's, and the rows give the system's sentences in full with its status as the mark. It also takes the outside body from the record and stops before drafting where there is one. It takes the customer's marker from the customer record as it is: code places the row of the marker first, the words in the first line of the summary and the words on the operator's procedure for vulnerable customers in the proposal. Your layer returns the same dates and statuses, counted with the same holidays and the same rule for the day received as day 0. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_complaint_response` stores nothing and answers with a reason when:

- the complaint is with an outside body;
- a category is not one of the five of the code;
- no main category is sent and the proposal treats the record as a complaint, or a second category is sent without a main one;
- a mark or the proposal is not one of the fixed choices, or the body has no row;
- the customer record says the customer is recorded as vulnerable and the draft holds no row marked recorded as vulnerable, or its proposal does not name the operator's procedure for vulnerable customers; or the customer record does not, and the draft holds such a row or names that procedure. The reason names the row;
- the system holds no such complaint.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each draft on the complaint, with who wrote it, a time and a version number, and keeps earlier versions. A draft holds the categories, the rows, the response, the log entry, the proposal and the summary. It leaves the complaint's status as it was, sends nothing, acknowledges nothing and gives nothing. Choose where drafts live in your estate: a table beside the complaints log, or a draft field of the case. The desk reads them with `list_complaint_responses`. Sending the response and recording what is given are two separate changes, held by a named complaints officer, and the agent does not hold them.

## What reaches the model

Six agent steps call three model agents: the complaint reader, the response drafter and the response checker. Each message names the complaint's id, and on a second reading it also holds the faults of the agent's first answer and that answer. The reader reads with its own tools: the complaint as received with the customer's text and any further letter, the contacts on the account with their notes, the bills the complaint names and the complaints code. The drafter is handed the checked findings: the customer's name, the categories, the customer's words and the notes it must answer. The checker is handed the drafter's sentences. Both read the same records with their own tools. The customer's name, the account, the line and the bills reach them. The customer's marker does not: none of their reads holds it, code places it, and no answer of a model can add it or take it away. The customer's text, the letters and the notes are free text and may hold personal data, such as a name, a phone number, an address, an amount or a health or safety matter the customer raises. The rows, the dates, the proposal and the save are not given to them. A complaint with an outside body makes no model call.

## The largest piece of work

A working-day calendar with the operator's public holidays, and a deadline service on top of the complaints log that counts every date of the code from the day received and gives each a status on the operator date. The join of the complaint to the CRM's account and its recent contacts, and keeping a customer's letter or email with the complaint record, are second, smaller pieces.
