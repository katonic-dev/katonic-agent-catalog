# SIM Swap Check: what your systems must give

The simulated operator answers one read of a SIM swap request with the request, its documents as text, the line, the account and the customer, already compared field by field and with every change on the account counted in days before the request. A second read asks the network for the last SIM change and counts the hours back from the moment the request was received. The model agent of this workflow, the SIM swap reader, reads the request plainly, as it was received, with two more reads that work nothing out: the account as held and the contacts on it. A request intake system does not return the account beside the request, and a network look-up counts from the time of the call. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_sim_swap_request` | Read | SIM swap intake in the shop, contact-centre or online channel, with the CRM, line provisioning and the contact history behind it |
| `get_identity_procedure` | Read | The operator's written identity procedure, a document store or a policy register |
| `get_sim_swap_request_as_received` | Read | SIM swap intake, with the documents attached to the request |
| `get_sim_swap_account` | Read | The CRM's account record, with the account holder's identity document, the people recorded as authorised and the change history |
| `list_sim_swap_contacts` | Read | The contact history, by account and time |
| `check_recent_sim_change` | Read | The network's subscriber record of the last SIM change, through a SIM swap look-up interface. It is sent as a POST and saves nothing |
| `save_sim_swap_check` | Draft | A store for drafts that you choose. An intake system has no check draft of its own |

## What `get_sim_swap_request` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request as received: id, status, time received, channel, shop, who took it, line, phone number and account | Raw | The intake record |
| The requester as given: name, date of birth, identity document number and who they say they are | Raw | The intake record |
| The reason, any loss report reference and the identity check of the member of staff | Raw | The intake record |
| Every document presented, with its id, kind and what it shows as text | Raw | The intake record, with documents held as text |
| The decision and the fraud desk's decision, empty until recorded | Raw | The intake record |
| The count of checks saved on the request | Computed | A count in the draft store |
| The line with its SIM and the date of its last change | Joined | Request to line provisioning, by the line's id |
| The account with its authorised people, notes, changes and every line, and the customer whole | Joined | Request to the CRM, by the account's id |
| The exact comparison of name, date of birth and document number between the request and the customer record, each as same, different, not given or not held, with a sentence | Joined, then Computed | Request beside the customer record, then a letter for letter match |
| Whether the requester's name is the name of a person recorded as authorised, with a sentence | Joined, then Computed | Request beside the account's authorised people, then a match |
| Every change on the account in the 90 days before the request, each with the days before it and whether it falls inside the 14 days, with the two periods and a sentence | Joined, then Computed | The CRM's change history, then a count of days from the time received |
| The contacts on the account in the 30 days before the request, with a sentence | Joined, then Computed | Contact history by account and time, then a count |
| The last SIM change on the line record, with a sentence that the hours are not counted here | Joined | The line record |
| The operator date and the time received written out | Computed | A rule on the dates |

## What `get_sim_swap_request_as_received` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The request as received: id, status, time received, channel, shop, who took it, line, phone number and account | Raw | The intake record |
| The requester as given, the reason, any loss report reference and the identity check of the member of staff | Raw | The intake record |
| Every document presented, with its id, kind and what it shows as text | Raw | The intake record, with documents held as text |
| The decision and the fraud desk's decision, empty until recorded | Raw | The intake record |

## What `get_sim_swap_account` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The account: id, date opened, service and billing address, contact number, the people recorded as authorised and its notes | Raw | The CRM's account record |
| Every change on the account, with what changed, the channel and the date | Raw | The CRM's change history |
| The lines of the account, each with its number, kind and status, and no SIM date | Raw | Line provisioning |
| The account holder: id, name, date of birth and identity document | Joined | The account to the customer record, by the customer's id |
| The request's id the account was read for | Joined | Request to the CRM, by the account's id |

## What `list_sim_swap_contacts` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each contact on the account in the 30 days before the request: id, time, channel, the role of who handled it and its note | Joined | Contact history by account, with the request's time received |
| The count, and a sentence with the period read | Computed | A count over the contacts |

## What `get_identity_procedure` returns

This read is a policy document. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each step ID-1 to ID-7: id, title, the step as written, how it is judged, the limit as a figure where it has one and the rule at the limit | Raw | The written identity procedure |
| Who the procedure is written for, and the sentence on what it does not speak of | Raw | The written identity procedure |

## What `check_recent_sim_change` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The phone number and the hours asked about | Raw | The question as sent |
| The date and time of the last SIM change | Raw | The network's subscriber record |
| Whether the SIM changed within the hours, counted back from the time the request was received | Joined, then Computed | The network's record beside the intake time, then a time difference against the hours |
| The whole hours and the minutes from the last change to the request | Computed | A time difference |
| A sentence with the date, the hours and whether that is within the limit | Computed | Written from the figures |
| The request's id and time, and the line, the account and the customer whole | Joined | The intake record, line provisioning and the CRM |

## What the agent takes as given

The agent compares no field and counts no day or hour. The match of name, date of birth and document number, the standing of the requester among the authorised people, the days of each change on the account and the hours since the last SIM change are the system's, each with a sentence. A public SIM swap look-up counts from the moment of the call. Here the hours must be counted from the time the request was received, so your layer keeps that time and counts from it. The SIM swap reader reads the words: what each document is, the name, the date of birth and the number a photo identity document shows, whether the reason is a lost or stolen SIM, where two records disagree, a further point in a document or a contact note, and words aimed at an automated reader. Code holds each of its quotes to the records the graph read, and requires both sides where the system finds two values different or a loss report gives another reference than the request. Where you do not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_sim_swap_check` stores nothing and answers with a reason when:

- the system holds no such request;
- a row names a step the procedure does not have;
- a step ID-1 to ID-7 has no row;
- the proposal is not the next step the rows and the request call for, with their ids: pass it to the fraud desk to decide where a row is procedure silent; otherwise pass it to the fraud desk before any approval where a row is inside the limit, ID-5 is missing, ID-6 is worth a look or another row is worth a look (with its own line where no decision is recorded on the request); otherwise settle the steps marked missing or disagree; otherwise look at the request's documents;
- a mark is not one of the fixed choices, or a finding's kind is not one of its fixed choices.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each check on the request, with who wrote it, a time and a version number, and keeps earlier versions. It stores the rows in the order of the steps, further findings last. The findings, each with its step, its kind, what it says and the words of its records, and the notes for the fraud desk are stored only when they are sent, so a check of the earlier shape is kept as it was. It leaves the status of the request as it was, approves or refuses no swap and changes no SIM. Choose where checks live in your estate: a table beside the intake system, or a field of the request that only a draft may fill. The desk reads them with `list_sim_swap_checks`.

## What reaches the model

Two agent steps call the published SIM swap reader, which holds five reads: the request as it was received, the account as held, the contacts on the account, the identity procedure and the network's look-up. Its first message is one sentence with the request's id. Its second message is either one fixed sentence that asks for the word unchanged, or the first message, the faults code found in its answer and that answer. The system's comparisons and its counts of days are not sent to it, and none of its reads gives them. Its reads hold personal data: the requester's and the account holder's names, dates of birth and identity document numbers, the addresses and the notes of contacts. Run the reader on a model your data may go to.

## The largest piece of work

A request read that joins SIM swap intake to the CRM, line provisioning and contact history, compares the requester's details to the customer record and counts the days of each account change before the request. Beside it, a SIM change look-up that counts the hours from the time a request was received rather than from the time of the call.
