# Churn Prediction: what your systems must give

The simulated operator answers one read of a segment with every line on which a leaving measure is met, each as a whole case: the line, the customer, the account with its notes, the recent contacts and all six measures already worked out with their figures and sentences. A customer system does not. It holds lines and accounts, while usage, complaints, service quality and porting enquiries sit in other systems, and nothing in them measures a line against a threshold. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_subscribers_with_leaving_signs` | Read | The customer record and CRM, with usage records from rating and billing, complaints from the care system, service-quality measurements and porting enquiries behind it. Given a line's id, the same read for that one line |
| `get_leaving_measures` | Read | The written definitions of the six measures, kept by the retention team. The reader's tool |
| `get_line_leaving_measures_as_measured` | Read | The same measures as the list gives them, for one line, with the records counted behind them. The reader's tool |
| `get_line_notes_as_recorded` | Read | The CRM: the line with its status history, the account's notes and the contacts of the last 90 days, as they were recorded, with no customer, marker or measure. The reader's tool |
| `save_retention_list` | Draft | A store for drafts that you choose. A customer system has no retention list of its own |
| `list_approved_retention_offers` | Read | The product catalogue, or the register where marketing keeps its approved retention offers |

## What `list_subscribers_with_leaving_signs` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The segment, the operator date, the count of lines measured and a sentence on the list | Computed | A filter of lines by the kind of account, and a count |
| The day of the list, and whether a list is held for it: the operator date alone | Computed | A rule on the date. For another day the list is empty and the sentence says so |
| Which lines are listed: only lines with a usage or service-quality record, and only those with one measure or more met | Computed | A rule over the six measures below, for every line of the segment |
| The line: id, number, kind, plan, status, the day the minimum term ends | Raw | The customer system's line record |
| The line's status history, each status with the day it began, the day it ended and the reason | Raw | The customer system's history of the line |
| The customer: id, name and whether marketing contact is allowed | Joined | Line to account to customer record |
| The customer's marker: whether the customer is recorded as vulnerable, the day it was recorded and the role that recorded it, with a sentence. It carries no reason | Joined | Line to account to customer record, where care staff keep the marker by the operator's procedure for vulnerable customers |
| The account: id, unpaid balance, tenure in months, and its notes with each author's role and date | Joined | Line to account, with the account's balance from billing |
| The contacts of the last 90 days, each with date, channel, author's role, the matter and the note | Joined, then Computed | Account to the contact history, filtered by date |
| Usage down (`CH-1`): the average data a month over the three months before against the three before those, the fall in percent, met or not, with a sentence | Computed | Six whole calendar months of data usage per line from rating, bucketed and averaged |
| Complaints (`CH-2`): the count received on the line in 90 days, by id and date | Joined, then Computed | Line to the care system's complaints, filtered by date and counted |
| Contract ending (`CH-3`): the days from the operator date to the end of the minimum term | Computed | A difference of two dates, with a rule for exactly 60 days |
| Dropped calls (`CH-4`): the count recorded in 30 days | Computed | Daily dropped-call counts from service-quality records, summed over the window |
| Slow service (`CH-5`): the days below half the plan's speed in 30 days, home fibre only | Computed | Measured speeds against the plan speed, counted by day |
| Porting enquiries (`CH-6`): the count in 30 days, each with the contact's id | Joined, then Computed | Line to porting enquiries recorded in the contact history, filtered and counted |
| For every measure: its name, value, threshold, met as true or false, and a sentence | Computed | The operator's own measure definitions applied to the figures above |
| The measures met, by id | Computed | A list drawn from the six results |
| The facts an offer turns on: the kind of line, the plan, the unpaid balance and whether there is one, the tenure, the marketing consent, with a sentence | Joined, then Computed | Line, account and customer side by side, with a rule on the balance |
| The count of retention lists on file for the segment | Computed | A count in the draft store |
| What the system does not do, as a sentence | Raw | A fixed text |
| Given a line's id: that one line as the list gives it, with its own segment, or no line and a sentence that it is not on the list, and a refusal with the id written out for a line the system does not hold | Computed | The same rule, for one line |

## What the operator also holds for one line

The system can also read the leaving measures of one line by its id in a fuller form, `get_subscriber_leaving_measures`. The workflow does not call it. It gives:

| Part of the reply | Mark | What it takes |
|---|---|---|
| The line, customer, account, contacts, six measures, measures met and facts, as the list gives them | Joined, then Computed | The same joins and measures as the list, for one line |
| Whether the line is on the list, and the segment it is in | Computed | A rule on the measures met, and the kind of account |
| The data usage of each of the six months counted | Raw | Monthly usage records from rating |
| The complaints counted, by id and day received | Joined | The care system's complaints for the line |
| The days with dropped calls counted, and the days below half the plan speed | Raw | Service-quality records within the window |
| The porting enquiries counted, each with the id of the contact | Joined | Porting enquiries to the contact history |
| A sentence naming the measures met, and the count of lists on file | Computed | A count and a fixed wording |

## What `get_leaving_measures` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The six measures, CH-1 to CH-6: each with its name, its test, its threshold and its period | Raw | The written definitions the retention team keeps |
| What the system does not do, as a sentence | Raw | A fixed text |

## What `get_line_leaving_measures_as_measured` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The line's id and the operator's date | Raw | The line record and the system's date |
| The six measures, each with its value, threshold, whether it is met and a sentence with the figures and the ids of the records counted | Computed | The same measures as the list, for one line |
| The ids of the measures met | Computed | A rule on the measures |
| The records behind the measures: the monthly usage, the complaints, the days with dropped calls or below half the plan speed, and the porting enquiries, each enquiry with the id of the contact it was recorded from | Joined | Rating, the care system, service-quality records and porting enquiries to the contact history, by line |
| For a line the system does not measure, a refusal and no measure | Computed | The same rule as the list |

## What `get_line_notes_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The line: its id, number, kind, plan with its name, status, status history and the day the minimum term ends | Raw | The line record and the plan catalogue |
| The account's id | Raw | The line record |
| The account's notes, each named by the account's id, the word note and its place, with the role of who wrote it, its date and its text | Joined | The CRM's account notes, by the line's account |
| The contacts of the last 90 days, each with its id, date, channel, the role of who handled it, what it was about and its note | Joined | Contact history by account, within a window |
| No customer, no marker, no balance and no measure | Raw | Left out by design: this is the read a model is given |

## What `list_approved_retention_offers` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each offer: id, name, what it is, and who it may be offered to, as sentences | Raw | The catalogue's record of the approved offer |
| Each offer's conditions as facts: kinds of plan, plan ids, the leaving measures of which one must be met, no unpaid balance, the least tenure | Raw | The same record, kept as fields and not only as text |
| How a value exactly on a limit falls, as a sentence | Raw | The same record |
| The rule of the list: where more than one offer fits, the lowest number is proposed and the others named | Raw | A fixed rule kept with the offers |
| A sentence on the list | Computed | A count of the offers |

## What the agent takes as given

The agent measures nothing and counts nothing. Every value, threshold, count of days, percentage and the met or not met of each measure is the system's, and each row of the draft is written from the system's sentences. Code reads an offer's conditions against the system's facts, so those facts must arrive as fields with the same names and meanings, and the offers' conditions must be kept as fields and not only as text. Code also sets a fall of usage aside where the status history shows a suspension in the later period, so the status history must carry dates and a reason. Code marks the line of a customer recorded as vulnerable before any other reading and proposes no offer for it, so the marker must arrive as a field with every customer, true or false, and never inferred. Your layer returns the same figures and marks. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_retention_list` stores nothing and answers with a reason when:

- the segment is not consumer or business;
- an entry names a line the system does not hold;
- an entry, as the proposed offer or as an offer also fitting, names an offer the catalogue does not hold;
- an entry proposes an offer for a customer whose marketing contact is not allowed;
- an entry for a customer recorded as vulnerable is not marked recorded as vulnerable, or proposes an offer, or an entry marked recorded as vulnerable is for a customer the record does not mark. The refusal names the line and the customer;
- a mark or the proposal is not one of the fixed choices, or the list has no entry;
- a save for one line holds another entry than the one for that line.

The system does not check a reason, a mark, or whether an offer's conditions are met. Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each list for its segment, with who wrote it, a time and a version number, and keeps earlier versions. The entry of one line asked for by its id is kept apart from the segment's list, with versions of its own for that line. Each entry stores the line, the customer, the reasons, the offer, the offers also fitting and the mark. It contacts no customer, sends no offer and changes no line, account or customer record. Its answer names the lines of the system's list that have no entry and any entry for a line not on the list. Choose where drafts live in your estate, for example a table beside the CRM that the retention team can read. The team reads them with `list_retention_lists`, and the entries of one line with that line's id.

## What reaches the model

Two agent steps call one published chat agent, the retention reader: its first answer and one second reading. Its message names the segment, the day and the lines it is to read: each line whose customer record allows marketing contact, does not record the customer as vulnerable, has a measure met that a suspension does not set aside, and has a note or a contact. It then reads with its own three tools: the written measures, each line's measures as measured, and each line's notes and contacts as recorded. These give the line's number, plan and status history, the account's notes and the contacts of the last 90 days, each with its id or name, date, the author's role and its text, and the measures with their figures and the records behind them. The customer's name and id, the marker, the balance, the tenure, the marketing record and the offers are given as no field of any of them, though a note's text may name a person. No answer of the model can add or take away the marker, choose an offer or change a figure: code writes every row. The notes and contacts are staff's free text and may hold personal detail about the customer, and words in them aimed at an automated reader reach the model: the row shows them and nothing of them is followed.

## The largest piece of work

A churn feature pipeline: for every line, six months of usage, the complaints, the dropped calls and speed readings, the porting enquiries and the term end, gathered from several systems by line id and measured against the operator's thresholds each week. The offer register with its conditions as fields is a second, smaller piece.
