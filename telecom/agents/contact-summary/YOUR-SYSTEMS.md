# Contact Summary: what your systems must give

The simulated operator answers one read of a transcript with the whole contact: every turn numbered in order, the system's counts of turns and minutes, the customer, the account with every line and its number, and the case with the notes confirmed on it so far. A contact-centre platform does not. It keeps the recording or the chat log, while the customer, the account and the case sit in the CRM and the case management system. This page lists what that read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_transcript` | Read | Contact-centre transcripts, with speech-to-text for calls, the CRM's customer and account records and case management behind it |
| `list_contact_history` | Read | The CRM's contact history of the account |
| `get_transcript_as_recorded` | Read | The contact-centre platform's transcript alone |
| `get_case_as_recorded` | Read | Case management's case record with its notes |
| `list_contact_history_as_recorded` | Read | The CRM's contact history of the account, as held |
| `save_contact_summary` | Draft | A store for drafts that you choose. A transcript store and a case system have no summary draft of their own |

## What `get_transcript` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The transcript: id, kind (call or chat), start and end times, the contact it records, the case, the account, the line it is recorded on | Raw | The contact-centre platform's record of the interaction, tagged with the CRM's ids |
| The care agent who took the contact, by name and staff id | Raw | The same record, or the platform's agent directory |
| Every turn, with its time, its speaker (customer, care agent or system) and its text, with the mark `[inaudible]` where speech could not be made out | Raw | The chat log, or the call as speech-to-text with speakers told apart |
| The turns put in time order and numbered from 1 | Computed | A sort on the turn times |
| The count of turns, the turns by speaker, the minutes from first turn to last, with a sentence | Computed | Counts and a time difference |
| The operator date | Raw | The system's date |
| The count of contact summaries on file for the transcript | Computed | A count in the draft store |
| The customer, whole: name, whether a person or a business, date of birth and identity document where held, marketing consent | Joined | Transcript to account to the CRM's customer record |
| The account: addresses, contact number, people authorised on it, notes and changes, with every line and its number, plan and SIM | Joined | Transcript to the CRM's account and line records |
| The line the contact is recorded on, whole, with a sentence | Joined | Transcript to the line record |
| The case: status, date opened, matter, customer, account and line, its confirmed notes, its contacts and transcripts by id | Joined | Transcript to case management by the case id |
| On the case: the customer's name, the line's number, the count of summaries on file across its transcripts, and a sentence with the counts | Joined, then Computed | Case to customer and line, then counts |

## What `list_contact_history` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Every contact of the account, oldest first: id, line, date, channel, status, the role of the author, a few words on the matter and the note | Raw | The CRM's contact history |
| Beside each contact, the transcript and the case it is the record of, where there is one | Joined | Contact to transcript and case by id |
| The count, and a sentence with it | Computed | A count |

The graph reads it once, for the account of the transcript, so that code can hold a quote of an earlier contact to its note.

The transcript reader holds the next three reads and no other. Each gives a record as it was held, with nothing counted, joined or judged.

## What `get_transcript_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The transcript: id, kind, status, start and end, the contact, the case, the account and the line by id, and the care agent | Raw | The contact-centre platform's record |
| Every turn in time order, numbered from 1, with its time, its speaker and its text | Computed | A sort on the turn times, the same numbering as `get_transcript` |

## What `get_case_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The case: id, status, date opened, matter, the customer, account and line by id, its contacts and transcripts by id | Raw | Case management's record |
| Every confirmed note, oldest first, numbered from 1, with its author's role, its date and its text | Computed | A sort on the note dates. A quote names a note by this number, such as `CAS-1612 note 1` |

## What `list_contact_history_as_recorded` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Every contact of the account, oldest first, as held, with no transcript or case beside it | Raw | The CRM's contact history |

## What the agent takes as given

The agent counts nothing. The turn numbers, the count of turns, the minutes, the date and the start and end times in the summary are the system's, and every quote the model gives is held to the turn number the system assigned. Code matches each phone number the customer says against the account's lines, so the account must arrive with every line and its number. Code sets the case's line beside that match, so the case must carry its line. Your layer returns the turns already numbered in time order and the same counts. Where you do not return the sentence of counts, change the code step that writes the summary to build it from the figures.

## What the save refuses

`save_contact_summary` stores nothing and answers with a reason when:

- a point names a turn number the transcript does not have;
- one of the three points (why the customer made contact, what was agreed, still to do) has no row;
- the proposal says the note is to read and confirm while a row is marked worth a look, unclear, not agreed, disagree or words aimed at a reader;
- a point, a mark or the proposal is not one of the fixed choices, a turn is not a number, or the body has no point or no note;
- the system holds no such transcript.

The system checks the turn numbers and nothing else: it does not check what a row says against the transcript. Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each summary on the transcript, with the case's id, who wrote it, a time and a version number, and keeps earlier versions. The rows are stored in the order of the three points, further findings last. It puts no note on the case, leaves the case's status as it was and tells nobody. Choose where drafts live in your estate: a table beside the case system, or a draft field of the case that only the care agent can promote to a note. The desk reads them with `list_contact_summaries`. Putting the confirmed note on the case is a separate change, held by the care agent who took the contact, and the agent does not hold it.

## What reaches the model

The transcript reader is the one model agent. It reads the transcript as it was recorded, and may read the case with its notes and the contact history of the account, through the three plain reads. Its answer comes back to the graph, and its second reading is sent its first answer with the faults found in it. The turns are the customer's own words and may hold personal data: a name, a phone number, an address or an account detail said in the call or the chat. The notes and the contacts may hold the same. The customer record, the account with its lines and the save are not in the reader's reads.

## The largest piece of work

A transcript service that gives every contact as numbered turns with speakers told apart, joined to the CRM's account with its lines and to the case by id. For calls this rests on speech-to-text with speaker separation and a mark where speech could not be made out. The counts are small once the turns are held.
