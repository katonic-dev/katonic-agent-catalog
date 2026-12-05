# Fraud Detection: what your systems must give

The simulated operator answers one read with the whole night's list of flagged accounts, each account already joined to its customer, lines and notes and already measured against the seven written fraud patterns. A fraud management system does not hand over registrations, line openings, call counts and bills already set against each pattern with a sentence. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_flagged_accounts` | Read | Fraud management, with the CRM, network registration records, line provisioning, call detail records and rating and billing behind it. Given an account's id, the same read for that one account |
| `get_fraud_patterns` | Read | The operator's written fraud patterns, a document store or a rules register |
| `save_fraud_referral` | Draft | A store for drafts that you choose. A fraud management system has no referral draft of its own |

## What `list_flagged_accounts` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The list: its id, the date of the screening and the accounts on it | Raw | The night's screening output in fraud management |
| The night of the list, and whether a list is held for it: the night screened on the operator date alone | Computed | A rule on the date. For another night the list is empty and the sentence says so |
| The period: the seven days up to the operator date, with a sentence | Computed | A rule on the date |
| For each account: its id, kind, opening date, service address and any block of numbers for its own use | Raw | The CRM's account record |
| For each account: the customer's id, name and kind | Joined | Account to customer, by the customer's id |
| For each account: the customer's marker, whether the customer record says the customer is recorded as vulnerable, with a sentence that gives the day and the role that recorded it. It carries no reason | Joined | Account to customer record, where care staff keep the marker by the operator's procedure for vulnerable customers |
| For each account: every line with its number, kind, opening date and status | Joined | Account to line provisioning |
| For each account: the notes on the account, each with its author's role, date and text | Raw | The CRM's notes |
| For each account: the seven patterns, each with the measured value in words, the threshold, the standing (met, not met, cannot be told) and a sentence | Joined, then Computed | Each pattern's records gathered by line, then measured against its figure (see the next table) |
| For each pattern that is met: the records behind the value by id | Joined | The registrations, line openings, call hours, call days or bills the measure used |
| For each account: the patterns met and the patterns that cannot be told, with a sentence | Computed | A count over the seven standings |
| For each line: the outgoing calls of each day of the period, as a sentence | Computed | A sum of daily call counts in the period |
| The service address of the account set beside the addresses the line-opening records give, same or not, with a sentence | Joined, then Computed | Account to line-opening records, then a comparison character for character |
| The fraud desk's decision on the account, where one is recorded | Joined | The decision record, by the account's id |
| The accounts with a pattern met, the count of saved drafts and the list's sentence | Computed | Counts over the measured accounts and the draft store |
| Given an account's id: that one account as the list gives it, or no account and a sentence that it is not on the list, and a refusal with the id written out for an account the operator does not hold | Computed | A look-up in the screening output and the CRM |

## How each pattern is measured

The measures behind the seven patterns of each account of the list are these.

| Part of the reply | Mark | What it takes |
|---|---|---|
| FP-1: the closest pair of registrations of one line at two sites at least the set distance apart, with the kilometres and the minutes between them | Joined, then Computed | Network registrations by line and time, sites with their places, then a distance and a time difference |
| FP-2: the lines opened in the period on one identity document number, with those opened outside it | Joined, then Computed | Line-opening records across all accounts, matched by document number, then a count in the period |
| FP-3: the lines opened in the period at one service address, with the records that give none | Joined, then Computed | Line-opening records across all accounts, matched by address, then a count |
| FP-4: the hour with the most calls of six seconds or shorter, its number range, and whether that range is the account's own block | Joined, then Computed | Call detail records counted by hour and range, then set beside the account's block |
| FP-5: the day with the most calls from another operator presenting a line's number that the line's own records do not show | Joined, then Computed | Calls received from other operators set against the line's own outgoing calls, then a difference |
| FP-6: the usage charges of the current bill period against the average of the last three bills, as a number of times | Joined, then Computed | Rating and billing, the open period and three closed bills, then an average and a ratio. Cannot be told with fewer than three bills |
| FP-7: the day with the most minutes to high-cost destination ranges on a line opened 30 days or fewer before that day | Joined, then Computed | Call detail records by destination range, the line's opening date, then a count of days and a sum of minutes |
| For every pattern: the measured value as a figure, whether met, and the records behind it by id | Computed | The same measures, kept whole |
| The calls by day with their total, the two addresses as records, the period and the count of saved drafts | Computed | Sums, a comparison and a count |

## What `get_fraud_patterns` returns

This read is a rules register: the operator's written patterns. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each pattern FP-1 to FP-7: its id, title, test as one sentence, threshold in words, the rule on a value exactly at the limit and what is measured | Raw | The written fraud patterns |
| The period the counts are taken in, with its first and last day | Computed | A rule on the date |
| The sentence on how many patterns there are | Computed | A count |

## What the agent takes as given

The agent measures nothing. Every standing, every distance, count, sum and ratio, and every sentence that says which way a limit falls is the system's, as is the comparison of the two addresses. The code steps write each row from the system's sentences and read no figure of their own. Code gives the account of a customer recorded as vulnerable a row of its own and proposes needs a person for it where a pattern is met, so the marker must arrive with every customer, true or false, and never inferred. Your layer returns the same standings and figures. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_fraud_referral` stores nothing and answers with a reason when:

- an entry names an account that is not on the night's list;
- a save for one account holds another entry than the one for that account;
- a row names a pattern other than FP-1 to FP-7;
- an entry proposes refer and holds no row;
- an entry proposes no referral and holds a row marked met;
- the entry of an account whose customer is recorded as vulnerable holds no row marked recorded as vulnerable or proposes refer, or the entry of any other account holds such a row. The refusal names the account and the customer;
- a mark or a proposed step is not one of the fixed choices.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each draft of the referral list with who wrote it, a time and a version number, and keeps earlier versions. The entry of one account asked for by its id is kept apart from the night's referral list, with versions of its own for that account. Beside each entry it stores its own measurement of the account at the time of the save, and for the night's list it names the accounts of the list with no entry. It touches no account, line or decision, refers nobody and suspends no line. Choose where drafts live in your estate: a table beside the fraud management system is enough. The fraud desk reads them with `list_fraud_referrals`, and the referrals of one account with that account's id.

## What reaches the model

One step calls the model, and only where an account of the run holds a note. For each such account it is given the account's id, each line's id and status, each pattern's standing and the system's sentence, the system's sentence on calls by day, and each note with its date, its author's role and its text. It is also given every written pattern with its title and test. The pattern sentences can carry personal data: an identity document number, a service address, a line's number and the sites where a line registered. The customer's name, the account record, the customer's marker, the address comparison and the records behind each measure are not sent. Code places the marker in the row and the summary, and no answer of the model can add it or take it away.

## The largest piece of work

A fraud measurement service that gathers, for each account, registrations, line openings across all accounts, call detail records and bills, and measures the seven patterns with the records behind each value. The night's screening list, the address comparison and the joins to the CRM are smaller pieces beside it.
