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

## What `get_porting_rules` returns

This read is a policy document. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each rule PR-1 to PR-8: id, title, the rule as written, how it is judged, the limit as a figure where it has one and the rule at the limit | Raw | The written porting rules |
| Who the rules are written for, and the sentence on what they do not speak of | Raw | The written porting rules |

## What the agent takes as given

The agent compares no value and counts no day. Same, different and missing for each field, the numbers of a range not on the losing account, the days since the authorisation and since the last port, and the earliest and latest dates in working days are the system's, each with a sentence. A mark in a row follows from the system's result by a fixed rule in the code step. Your layer returns the same results, and it needs a working-day calendar that knows the public holidays. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_porting_check` stores nothing and answers with a reason when:

- the system holds no such porting request;
- a row names a rule the porting rules do not have, or a rule has two rows;
- a rule PR-1 to PR-8 has no row;
- a mark says the opposite of the system's own comparison or count, such as met where the name is different or the last port is too recent, or not met where the figure meets the limit;
- the proposal is not the one the rows and the read call for: what holds for a rule marked rules silent; otherwise the numbers of a range not on the losing operator's record; otherwise whether the note settles a name or reference number; otherwise the rules marked not met or missing; otherwise a decision on the request, with the dates the rules allow;
- a mark is not one of the fixed choices.

Your layer makes the same checks, or the code step before the save does. The check against the system's own result needs your layer to keep the comparisons and counts, not only to return them.

## Where the draft is kept

The simulated operator keeps each check on the porting request, with who wrote it, a time and a version number, and keeps earlier versions. It stores the rows in the order of the rules and keeps its own earliest and latest date beside the draft. It leaves the status of the request as it was, moves no date and lets no held order go on. Choose where checks live in your estate: a table beside the portability system, or a field of the request that only a draft may fill. The desk reads them with `list_order_drafts`. Recording the porting desk's decision is a separate change for a named person, which no agent holds.

## What reaches the model

One step calls the model. It is given the request's id, the id and title of each rule, the authorisation's words where the request carries one, each value the system gives as different with both sides, and the request's free text and each note on the account. These carry personal data: a customer's name as given on the request and on the losing operator's record, a reference number, and whatever a note or the free text says. The numbers, the dates, the counts, the account record and the open orders are not sent.

## The largest piece of work

A porting case read that joins the request and the losing operator's response to the CRM and to open orders, compares the fields, and counts days and working days against a calendar of weekends and public holidays. The save then needs the same comparisons kept on the server side, so that a mark that contradicts them is refused.
