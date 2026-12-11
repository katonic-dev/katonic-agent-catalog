# Number Porting Check: what your systems must give

The simulated operator answers one read of a porting request with the request, the losing operator's record, the account at the operator with its notes and the open orders that name the number, already compared field by field and with every count of days and working days done. A number portability system holds the request and the losing operator's answer. It does not compare the two, count working days over the public holidays or bring in the account's notes. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_porting_request` | Read | Number portability, with the losing operator's response, the CRM and order management behind it |
| `get_porting_request_as_received` | Read | Number portability, with the losing operator's response as received |
| `get_porting_authorisation` | Read | The document store that holds the letter of authorisation a request arrived with, as text |
| `list_porting_contacts` | Read | The CRM's notes and contact history, by account |
| `count_porting_days` | Read | A working-day calendar with weekends and public holidays, beside the request |
| `get_porting_rules` | Read | The operator's written porting rules, a document store or a policy register |
| `save_porting_check` | Draft | A store for drafts that you choose. A portability system has no check draft of its own |

## What `get_porting_request` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request as received: id, status, time received, losing operator, customer and account | Raw | The portability system's request record |
| The request's content: the number or the range, the name, the reference number, the authorisation with its date and words, the port date asked for and any free text | Raw | The portability system's request record |
| The losing operator's record: the name or none, whether the line is registered, the reference number, and each number with its status and the date it was last ported | Raw | The losing operator's response, as received |
| The decision, empty until the porting desk records one | Raw | The request record |
| The count of checks saved on the request | Computed | A count in the draft store |
| The comparison of the name and the reference number, each as same, different or missing, with both values, the side it is missing on and a sentence | Computed | A match of the request against the losing operator's record. The name ignores capital letters and spacing, the reference number is letter for letter |
| For each number asked for: whether it is on the losing operator's record, with its status there | Computed | A match of each number, spaces ignored |
| The range: whether the request is for a range, how many numbers are on the losing account and which are not | Computed | A count over the matches |
| The days from the authorisation to the day received, against the limit of 30, with whether it meets it | Computed | A count of days |
| The days from the last port of any number to the day received, against the limit of 60, with whether it meets it | Computed | The latest last-ported date, then a count of days |
| The earliest and the latest port date the rules allow, the working days to the date asked for, and whether it falls inside, too early or too late | Computed | A working-day calendar with weekends and public holidays, counted from the day received |
| The account at the operator whole, with its lines and notes, and the customer | Joined | Request to the CRM, by the account's id |
| The notes on the account as one sentence | Joined, then Computed | The CRM's notes, written out with their dates and authors' roles |
| The open orders that name a number of the request, each with its state and open step, with a sentence | Joined | Order management, matched by number |
| The operator date and the time received written out | Computed | A rule on the dates |

## What `get_porting_request_as_received` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request as received: id, status, time received, losing operator, customer and account | Raw | The portability system's request record |
| The request's content: the number or the range, the name, the reference number, the authorisation as the request gives it, the port date asked for and any free text | Raw | The portability system's request record |
| The losing operator's record as it was received, and the decision, empty until recorded | Raw | The losing operator's response and the request record |

## What `get_porting_authorisation` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each document of authorisation the request arrived with: its own id, its kind and its whole text | Raw | The document store, with a scanned letter held as text |
| A sentence that says how many arrived, or that none did | Computed | A count over the documents |

## What `list_porting_contacts` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The account holder's id and name | Joined | The request's account to the customer record |
| The account's notes, each with its date, the role of who wrote it and its text | Joined | Request to the CRM, by the account's id |
| Every contact on the account, oldest first: id, date, channel, the role of who handled it, what it was about and its note | Joined | Contact history by account |
| A sentence with the count of notes and contacts | Computed | A count |

## What `count_porting_days` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The days from the authorisation on the request and from the last port of any number to the day received | Computed | A count of days, with no limit set against it |
| The dates 2 and 30 working days after the day received, and the working days to the date asked for | Computed | A working-day calendar with weekends and public holidays |
| A sentence that gives each figure | Computed | Written from the figures |

## What `get_porting_rules` returns

This read is a policy document. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each rule PR-1 to PR-8: id, title, the rule as written, how it is judged, the limit as a figure where it has one and the rule at the limit | Raw | The written porting rules |
| Who the rules are written for, and the sentence on what they do not speak of | Raw | The written porting rules |

## What the agent takes as given

The agent compares no value and counts no day. Same, different and missing for each field, the numbers of a range not on the losing account, the days since the authorisation and since the last port, and the earliest and latest dates in working days are the system's, each with a sentence. A mark in a row follows from the system's result by a fixed rule in the code step. The porting reader reads the words: who signed the letter of authorisation and whether that is the account holder, whether a note or a contact bears on a name or a reference number that differs, a matter no rule speaks of, and words aimed at an automated reader. Code holds each of its quotes to the records the graph read, requires every note and contact to be judged against a value that differs, and keeps a letter it reads as signed by the account holder to words that give the account holder's name after the word sign. Your layer returns the same results, and it needs a working-day calendar that knows the public holidays. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_porting_check` stores nothing and answers with a reason when:

- the system holds no such porting request;
- a row names a rule the porting rules do not have, or a rule has two rows;
- a rule PR-1 to PR-8 has no row;
- a mark says the opposite of the system's own comparison or count, such as met where the name is different or the last port is too recent, or not met where the figure meets the limit;
- the proposal is not the one the rows and the read call for: what holds for a rule marked rules silent; otherwise the numbers of a range not on the losing operator's record; otherwise whether the note settles a name or reference number; otherwise the rules marked not met or missing; otherwise a decision on the request, with the dates the rules allow;
- a mark is not one of the fixed choices, or a finding's kind is not one of its fixed choices.

Your layer makes the same checks, or the code step before the save does. The check against the system's own result needs your layer to keep the comparisons and counts, not only to return them.

## Where the draft is kept

The simulated operator keeps each check on the porting request, with who wrote it, a time and a version number, and keeps earlier versions. It stores the rows in the order of the rules and keeps its own earliest and latest date beside the draft. The findings, each with its rule, its kind, what it says and the words of its records, and the notes for the porting desk are stored only when they are sent, so a check of the earlier shape is kept as it was. It leaves the status of the request as it was, moves no date and lets no held order go on. Choose where checks live in your estate: a table beside the portability system, or a field of the request that only a draft may fill. The desk reads them with `list_order_drafts`. Recording the porting desk's decision is a separate change for a named person, which no agent holds.

## What reaches the model

Two agent steps call the published porting reader, which holds five reads: the request as it was received, its letter of authorisation, the notes and contacts on its account, the porting rules and the day counts. Its first message is one sentence with the request's id. Its second message is either one fixed sentence that asks for the word unchanged, or the first message, the faults code found in its answer and that answer. The system's comparisons and its judgement of each count against a limit are not sent to it, and none of its reads gives them. Its reads hold personal data: the names on the request, on the losing operator's record and on the letter, the reference numbers, and whatever a note or a contact says, such as the death of an account holder. Run the reader on a model your data may go to.

## The largest piece of work

A porting case read that joins the request and the losing operator's response to the CRM and to open orders, compares the fields, and counts days and working days against a calendar of weekends and public holidays. The save then needs the same comparisons kept on the server side, so that a mark that contradicts them is refused. Beside it, the letters of authorisation held as text, which a scanned letter is not until it is read.
