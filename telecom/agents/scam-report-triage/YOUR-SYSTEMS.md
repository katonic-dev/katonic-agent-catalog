# Scam Report Triage: what your systems must give

The simulated operator answers one read with every scam report of a period already grouped by sender, each group counted by reports and by different customers, set against the minimum of the blocking procedure and checked against the operator's own lines. A fraud management or complaints system holds the reports one by one. It does not group them character for character, count customers or look a sender number up in the line records. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_scam_reports` | Read | Fraud management or the scam reporting channel, with the CRM behind it |
| `get_scam_report_groups` | Read | The same reports, with the CRM and line provisioning behind them |
| `get_scam_sender_group` | Read | The same reports of one sender, with the CRM and line provisioning behind them |
| `get_blocking_procedure` | Read | The operator's scam categories and blocking procedure, a document store or a rules register |
| `save_scam_triage` | Draft | A store for drafts that you choose. A reporting channel has no triage draft of its own |

## What `list_scam_reports` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The period: seven days up to the last day asked for, or up to the operator date, with a sentence | Computed | A rule on the date |
| Each report: its id, date, whether a call or a message, the sender exactly as reported, the wording as the customer gave it | Raw | The report as received |
| Each report: the ids of the customer, account and line of the person who reported it | Raw | The report as received |
| Each report: the customer who reported it, by id and name | Joined | Report to the CRM, by the customer's id |
| Each report: the date written out, and for a report with no wording a sentence that says so | Computed | A rule on the date and on an empty field |
| The count of reports in the period, with a sentence | Computed | A count |
| The count of triages saved for the period | Computed | A count in the draft store |

## What `get_scam_report_groups` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The period, as in the list | Computed | A rule on the date |
| One group for each sender, the sender compared character for character, in the order of the first report | Computed | A grouping of the period's reports by the exact sender |
| For each group: whether the sender is a number or a sender name | Raw | The report as received |
| For each group: the report ids and their count, and each report briefly (id, date, call or message, wording, customer) | Computed | A count over the group's reports |
| For each group: the count of different customers, with any customer who made more than one report | Computed | A count of distinct customer ids, and the repeats |
| For each group: the minimum of five reports from five different customers, whether it is reached, with a sentence | Computed | Both counts set against the procedure's figure |
| For each group: whether the sender number is one of the operator's own lines, with the line, its account and its customer whole, and a sentence | Joined | Sender number to line provisioning, without spaces, then to the CRM |
| For each group: the reports that name the same sender outside the period, with their ids and dates, and a sentence | Computed | A search of all reports by the exact sender, outside the dates |
| For each group: the blocking requests already submitted for the sender in the period | Joined | The submitted requests, by sender and period |
| The count of reports, the senders that reach the minimum and the period's sentence | Computed | Counts over the groups |
| The count of triages saved for the period | Computed | A count in the draft store |

## What `get_scam_sender_group` returns

The scam reader reads the group of one sender with this operation. It is the group `get_scam_report_groups` gives for that sender, with the same marks.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The period, as in the list | Computed | A rule on the date |
| The group of the one sender asked for, compared character for character, with every part a group of `get_scam_report_groups` holds | Computed | The same grouping and counts, for one sender |
| The system's sentence on the minimum for that sender, again at the top of the reply | Computed | Both counts set against the procedure's figure |
| For a sender the period holds no report from, a sentence that says so and that a sender is compared character for character | Computed | A search of the period's reports by the exact sender |

## What `get_blocking_procedure` returns

This read is a rules register: the operator's written categories and procedure. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The categories SC-1 to SC-7, each with its id, name, text and whether a report of it may go into a blocking request | Raw | The written scam categories |
| The steps BP-1 to BP-7, each with its id, title, text, the figure it turns on, the rule at the limit and how it is judged | Raw | The written blocking procedure |
| The counts of categories and steps, with a sentence | Computed | A count |

## What the agent takes as given

The agent counts nothing. Every count of reports and of different customers, every answer on the minimum, the look-up of a sender number in the operator's lines and the reports outside the period are the system's, given in its sentences. The code steps write the counts from the system's sentence on the minimum and add no two counts together. Code compares wordings itself by a fixed rule. Your layer returns the same groups and counts. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_scam_triage` stores nothing and answers with a reason when:

- a blocking request names a sender the groups of the period do not hold, compared character for character;
- a blocking request names a sender below the minimum of five reports from five different customers;
- a blocking request names a sender number that is one of the operator's own lines;
- a blocking request is given the category SC-7, or holds a report the triage classes SC-7;
- no row is sent, or a mark, a category or the proposal is not one of the fixed choices;
- the last day of the period cannot be read as a date.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each triage on its period, with who wrote it, a time and a version number, and keeps earlier versions. Each row keeps the scam reader's sentence on its senders beside the system's count. Beside each drafted request it stores its own count of the sender and the reports as it holds them, and it notes the reports of the period given no class and any report id it does not hold. It submits no request, blocks no number or sender and changes no report. Choose where triages live in your estate: a table beside the reporting channel is enough. The fraud desk reads them with `list_scam_triages`. Submitting a request is a separate change for a named member of the fraud desk, which no agent holds.

## What reaches the model

Two agent steps call the scam reader, a published chat agent with three read tools: the reports of the period, the group of one sender, and the categories with the blocking procedure. Through them it reads the wordings, the senders, the report ids, the customers' ids, the system's counts and sentences, and the look-up of a sender number in the operator's lines. It holds no tool that writes. A wording is the customer's own text and can hold whatever the customer wrote, including words aimed at an automated reader: the reader reports them and the code steps check that no class rests on them. Where your guardrail profile screens for prompt injection, it screens these reads too.

## The largest piece of work

A grouping and counting service over the scam reports of a period: exact grouping by sender, counts of reports and distinct customers against the procedure's minimum, the reports outside the period, and a look-up of each sender number in the operator's own lines. The categories and the procedure are documents and a small piece.
