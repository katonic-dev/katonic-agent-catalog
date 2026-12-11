# Data Subject Request: what your systems must give

The simulated operator answers one read of a data subject request with the whole case: the identity check already settled as confirmed or not, the response date counted, and, for every system that holds personal data, the customer's records counted by kind, dated against the retention rule, and split where they name or belong to another person. No single system does that. The CRM, billing, the usage records, complaints handling, order management and trouble ticketing each hold their own records on the person, and none of them knows the retention rule of the others. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_data_subject_request` | Read | A privacy case tool, with an index of the person's records from the CRM, rating and billing, usage records, complaints handling, order management and trouble ticketing |
| `get_data_subject_request_as_received` | Read | The privacy case tool's record of the request, with the letter or email it arrived as, kept as text |
| `count_records_held` | Read | The same index of the person's records as the first read, counted, with nothing judged |
| `get_privacy_procedure` | Read | A document store or knowledge source that holds the privacy procedure |
| `get_data_map` | Read | The register of processing: which system holds which personal data, and for how long |
| `save_data_subject_assembly` | Draft | A store for drafts that you choose, kept on the request |

## What `get_data_subject_request` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request as received: the requester and the relation to the account holder as given, the customer and the account by id, the kind as logged (to see or to erase), the request's own words, the date received, the channel, the status | Raw | The privacy case record |
| The identity check: whether the requester was identified, is the account holder, or holds written authority on file, the documents on file, the date checked | Raw | The case record, filled in by the person who checked |
| The account holder's name, the account's status and the day it was closed | Joined | Case to the CRM, by the account's id |
| Whether identity is confirmed, with a sentence | Computed | A rule on the three answers of the check |
| The response date, 30 days after the date received, with the days from the operator date | Computed | A count of calendar days |
| The count of drafts on file | Computed | A count in the draft store |
| Nothing below, where identity is not confirmed | Computed | A gate on the identity status. Nothing is counted |
| For each entry of the data map: the system, what it holds, the retention rule and why | Joined | Case to the data map, entry by entry |
| The account, its lines and its contacts, kept while the account is open or until it was closed | Joined, then Computed | The CRM's account, lines and contact history, then counts |
| The bills, each kept 6 years from the date of the bill | Joined, then Computed | Billing's index of the person's bills, then a date for each |
| The call records and the monthly usage records, counted by line and month, each kept 12 months | Joined, then Computed | The usage records' index by line and month with a count, then a date for each group |
| The complaints, each kept 3 years from the day closed, with the count still open and so held | Joined, then Computed | The complaints index with each complaint's status and closing day |
| The orders, and the trouble tickets kept 2 years from the day closed | Joined, then Computed | The order and ticketing indexes, then a date for each |
| For each entry: the counts kept while the account is open, inside retention, on the last day of retention and past it, and the latest date any record is kept until | Computed | Each record's last day against the operator date. A record on its last day is still kept |
| The groups that name another person (the other number in each call record of the customer's own lines) and that belong to another person (a line another person uses, and its call records), each with the reason and the records | Computed | Each line's user against the account holder's name, applied to the call records |
| Each line of the account: its number, status, who uses it, and whether that is the account holder | Joined, then Computed | The CRM's lines, then a comparison of names |
| The notes of the customer's complaints, word for word, each with a reference, the author's role and the date | Joined | The complaints index, which carries each complaint's notes |
| A sentence for each entry, and one for the whole request | Computed | Written from the counts above |

The simulated operator counts from an index that each system reports for every customer: one entry for each bill, complaint, order and ticket, and one for each line and month of call and usage records, with the date its rule runs from and whether the line is used by another person. The records themselves stay in their systems.

## What `get_data_subject_request_as_received` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request: the requester and the relation to the account holder as given, the customer and the account by id, the kind as logged, the sentence logged as its text, the date received, the channel, the status | Raw | The privacy case record |
| The letter or email the request arrived as, word for word | Raw | The message as it arrived, kept as text. A letter that came on paper needs its text typed or scanned first |
| The identity check as staff recorded it: whether the requester was identified, is the account holder, or holds written authority on file, the documents on file, the date checked | Raw | The case record, filled in by the person who checked |

Nothing in this read is worked out: no identity status, no sentence, no response date and no record.

## What `count_records_held` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Whether anything was counted, and the operator date | Computed | The identity gate of the first read. Where identity is not confirmed nothing is counted, and the reply says so in one sentence |
| For each entry of the data map: the system, what it holds, the rule and why, the records by kind, the counts by standing of retention, the latest date kept until, and the groups that name or belong to another person | Joined, then Computed | The same counts as the first read, without its sentences |
| Each line of the account: its number, status, who uses it, and whether that is the account holder | Joined, then Computed | The CRM's lines, then a comparison of names |
| The notes of the customer's complaints, word for word, each with a reference, the author's role and the date | Joined | The complaints index |

It is the part of the first read that the model may see: counts and texts, and no sentence that judges them.

## What `get_privacy_procedure` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The eight steps, PP-1 to PP-8 in order, each with its id, title and text | Raw | The procedure as a document, held as numbered steps |
| A sentence that a matter no step covers is for the privacy officer | Raw | A fixed statement kept with the procedure |

This is a document store. Most of the work is to keep the procedure in numbered steps.

## What `get_data_map` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The six entries, DM-1 to DM-6: the system, what it holds, the retention rule, the months of retention, what the period runs from, and why the records are kept | Raw | The register of processing |
| A sentence that a record is kept until the last day of its period and is past retention from the day after | Raw | A fixed statement kept with the map |

## What the agent takes as given

The agent counts nothing and dates nothing. Whether identity is confirmed, every count by kind and by standing, the latest date kept until, the groups that concern other people and the response date are the system's, and code writes every row of the assembly from those fields and the data map's rules. The model reads the letter, the identity check as recorded and the complaint notes. Your layer returns the same counts and the same rule for the last day of retention. Where you do not return the sentences, change the code steps that write the rows and the reply to build them from the counts and dates.

## What the save refuses

`save_data_subject_assembly` stores nothing and answers with a reason when:

- the system holds no such request;
- the assembly holds no row, or a mark or the proposal is not one of the fixed choices;
- the identity check is not confirmed and a row is marked in scope;
- the identity check is not confirmed and the proposal is to approve a release or an erasure.

It checks nothing else: not the entries, the counts or the dates. Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each assembly on the request, with who wrote it, a time and a version number, and keeps earlier versions. It releases nothing, erases nothing and leaves the request's status as it was. Choose where assemblies live in your estate: a table beside the privacy case tool, or a record of the case that only a draft may fill. The privacy officer reads them with `list_data_subject_assemblies`. The release and the erasure are `release_data_subject_response` and `erase_customer_records`, changes for the named privacy officer that are given to no agent. Each is refused unless identity is confirmed, the request is open, an assembly has the version given and that assembly proposes that very thing. The simulated operator deletes no record when an erasure is recorded.

## What reaches the model

The request reader reads the request as received, whole: the requester's name and relation as given, the letter or email word for word, and the identity check as staff recorded it. It reads the procedure and the data map, and, where identity is confirmed, the records held: the counts, the lines with the names of the people who use them and their numbers, and the notes of the customer's complaints word for word. The identity status and the system's sentences are not sent to it. Personal data reaches it: the names of the requester, the account holder and the people who use the lines, the line numbers, and the complaint notes, which can name another person, such as a neighbour. A letter can hold words aimed at an automated reader: the code steps hold the reader's answer to the records, and a guardrail profile that screens for prompt injection can stop the run first.

## The largest piece of work

A personal data index: every system that holds personal data reports, for each customer, one entry per record or per line and month, with the date its retention rule runs from and whether the line is used by another person, and a retention service counts and dates those entries against the data map. The identity check and the response date are a small rule on the case record.
