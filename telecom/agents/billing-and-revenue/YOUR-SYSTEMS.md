# Billing & Revenue: what your systems must give

The simulated operator answers one read of a revenue assurance run with every difference between rated usage and billed amounts as a numbered row, each with its amounts, its tolerance standing and every record its cause could rest on, already checked: whether each rating rule was in force on the usage date, whether each usage record was loaded by the close, and whether a change of plan was billed as the working says. A billing system does not. Rated usage, billed lines, tariffs, plan changes and discounts sit apart, and nothing sets them side by side for each account after a cycle closes. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_revenue_assurance_run` | Read | Revenue assurance, set over rating and billing, the mediation load log, the tariff and rating rule tables, the plan change history of order management and the discount records |
| `get_revenue_assurance_run_as_recorded` | Read | The same revenue assurance store, the rows and their records as they were recorded, without the checks |
| `list_billing_notes` | Read | The change tickets of the billing and pricing teams and the notes of the rating team, from a ticketing tool or a wiki, filtered to the ones linked to the run |
| `get_rating_rule` | Read | The rating rule table: one rule with its rate and its dates, as the reader needs it |
| `sum_revenue_assurance_rows` | Read | The same revenue assurance store, asked for a total of chosen rows |
| `save_revenue_assurance_findings` | Draft | A store for drafts that you choose. A billing system has no findings draft of its own |

## What `get_revenue_assurance_run` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The run: id, the day it was made, the number of bills and accounts compared, the day the cycle closed, the tolerance rule | Raw | The revenue assurance run's own record |
| The period of the cycle from start to end, its days, and a sentence | Computed | The close date turned into a period |
| Whether the comparison is complete, the usage files not loaded, and a sentence | Computed | A check of the mediation load log against the days of the period |
| The count of rows, the rows over and within tolerance, the net difference, and a sentence | Computed | Counts and a sum over the rows |
| The count of findings drafts on file | Computed | A count in the draft store |
| For each row: its number, the account, the kind of charge and the charge | Raw | The run's row |
| For each row: the rated side, as the total of the rated usage records, or the tariff of the plan at the close less the discounts on record | Joined, then Computed | Account to rated usage, or to the plan's tariff and the discount records, then a sum |
| For each row: the billed side, as the billed lines and the discounts applied on the bill | Joined, then Computed | Account to the bill's lines and discounts, then a sum |
| For each row: the difference, billed less rated, within or over tolerance, with a sentence | Computed | A difference and the tolerance rule, with exactly one cent within |
| The plan the line holds at the close, with its tariff and monthly charge | Joined | Account to the plan and the tariff table |
| Any change of plan in the period, with its date and the two plans | Joined | Account to the plan change history |
| The rating rules named, each with its sentence and its dates | Joined | Usage records and billed lines to the rating rule table |
| Every usage record: date, quantity, rule, rated amount and the day it was loaded, with a sentence | Joined | Account to the rated usage records and their load dates |
| For each usage record: whether the rule was in force on the usage date, and whether it was loaded by the close | Computed | The rule's dates against the usage date, and the load date against the close |
| The billed lines one by one, with the rating rule each names | Joined | Account to the bill's lines |
| The discounts on record, with the period each covers, and the discounts applied on the bill | Joined | Account to the discount records and the bill |
| Where the plan changed, the working for each part of the period and whether the billed amount equals it | Computed | A pro-rata sum with a fixed rounding rule, and a comparison |
| The rated side and the billed side in words | Computed | A wording of the sums above |
| A correction recorded on the row, where there is one | Raw | The correction records |

## What `get_revenue_assurance_run_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The run: id, the day it was made, the number of bills compared, the cycle with a sentence, whether the comparison is complete with the usage files not loaded and a sentence, the tolerance rule | Computed | The run's own record, and the same check of the load log as the whole read |
| For each row: its number, the account, the kind of charge, the plan at the close, the rated side, the billed side, the difference, within or over tolerance, and a sentence on the difference | Joined, then Computed | The same sums as the whole read |
| Every usage record: date, what, where, quantity, unit, rule, rated amount and the day it was loaded, each date also written out | Joined | Account to the rated usage records and their load dates |
| Any change of plan, the billed lines with the rule each names, the discounts on record and the discounts applied on the bill | Joined | Account to the plan change history, the bill and the discount records |
| A sentence that the system does not say why a row differs | Raw | A fixed answer |

It leaves out what the whole read works out from the records: whether a rule was in force on the usage date, whether a record was loaded by the close, and the working for part of a period. The reader reads the records as they are; the code holds its answer to the whole read.

## What `list_billing_notes` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The run asked for, or none for every note | Raw | What was asked |
| Each note: its id, its kind (billing change ticket or rating rule note), its title, the day it was written, who wrote it, as a team, the runs it is linked to and its text as written | Raw | The ticket or the note, with the link a person made to the run |
| A heading for each note, naming its kind, its title, the day and the team, and the read's sentence with the count | Computed | A sentence from the fields and a count |

The read of the notes judges nothing and ties no note to a row. Which row a note bears on, and how, is the reader's reading, held by code to the rows of the run and their kind. A run the system does not hold is refused with its id written out.

## What `get_rating_rule` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The rule: its id, what it charges, its rate, the day it came into force, any end date, the rule it replaced or that replaced it | Raw | The rating rule table |
| Whether the rule is in force on the operator date, and its dates and rate in words | Computed | The rule's dates against the date, and a sentence |

## What `sum_revenue_assurance_rows` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each row found, with its account and its difference | Computed | The same rated and billed sums as the run, for the rows asked for |
| The row numbers the run does not have | Computed | A match of the numbers sent against the run |
| The count and the total of the differences, with a sentence, and a note where the comparison is not complete | Computed | A count and a sum |
| That it is a look-up and applied nothing | Raw | A fixed answer |

## What the agent takes as given

The agent adds up nothing. Every rated and billed amount, every difference, every tolerance standing, whether each rule was in force, whether each record was loaded by the close, whether a billed amount equals the working, and the count and total of each group are the system's. The code step finds each row's likely cause by a fixed order of questions over those fields, so each must arrive as a field or a yes or no, and it copies the system's sentences word for word into the findings. Your layer returns the same fields and standings. Where you do not return the sentences, change the code step that writes the findings to build them from the figures.

## What the save refuses

`save_revenue_assurance_findings` stores nothing and answers with a reason when:

- a row number is not a row of the run;
- a row is in more than one group;
- the proposal is not the one that follows from the run and the groups sent, the first of five that fits, with the run's dates and the groups' rows and cause;
- a mark is not one of the fixed choices, there is no proposal, there is no group, or a group has no row;
- the system holds no such run;
- a reading of a note names a note not linked to the run, a quote its note does not hold, a row the run does not have, a row whose group's mark does not go with the reading, or a reading that bears on nothing and still names a row or quotes words;
- words reported as aimed at an automated reader are not in their note.

The system does not check a likely cause or a mark against the records. Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps the findings on the run, with who wrote them, a time and a version number, and keeps earlier versions. At the save it adds to each group the count of its rows and their total, and names any row of the run in no group. It corrects no bill and marks no row. Choose where drafts live in your estate: a table beside the revenue assurance store. The team reads them with `list_billing_drafts`, given the run's id. Recording a correction is a separate change, held by a named member of the revenue assurance team, and the agent does not hold it.

## What reaches the model

The note reader reads through its tools: the run as it was recorded, with the account ids, the plans, the usage records, the billed lines and the discounts; the billing change tickets and rating rule notes linked to the run as they were written; and, where it asks, a rating rule. That text names accounts by id and no customer by name. No customer record is sent. A note can carry words aimed at an automated reader: code requires them reported, and they change nothing. Every cause of the groups still follows from the system's fields by code.

## The largest piece of work

A revenue assurance comparison engine: after each cycle closes, set the rated usage beside the billed amounts for every account, check each usage record against the rating rule's dates and the close, work the pro-rata charge of every change of plan, and know whether every usage file of the period was loaded. Many operators own such a tool already. The work is then to give each row its records as fields, and to link the change tickets and rating notes of each cycle to its run, which a person does when the ticket is written.
