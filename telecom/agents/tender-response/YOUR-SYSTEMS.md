# Tender Response: what your systems must give

The simulated operator answers one search with the matches of every question of a tender at once, each source whole and each already marked in date or expired on the operator date. A document library does not. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_tender` | Read | The tender register or bid management, with each tender's questions |
| `search_approved_answers` | Read | A library of approved bid answers and certificates: a document store or a knowledge source |
| `save_tender_response` | Draft | A store for drafts that you choose, beside the tender register |

## What `get_tender` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The tender: id, the buyer, the date received, the closing date, the bid manager, the status | Raw | The tender register's record |
| The responses recorded as submitted, with the version, who submitted it and the day | Raw | The tender register's record |
| The questions, each with its number and its text word for word | Raw | The tender's questions, kept as numbered text. A tender that arrives as a document needs its questions split out and numbered first |
| The count of saved responses on file | Computed | A count in the draft store |
| The days from the operator date to the closing date, the count of questions, and a sentence | Computed | A date difference and a count |

## What `search_approved_answers` returns

This read is a search of a document store. The sources come back whole and as held, and most parts are Raw. The agent calls it once with the tender's id.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The tender's id and the operator date | Raw | The request, and the system's date |
| For each question: its number and its text | Joined | The tender's questions, read by the tender's id |
| For each question: the sources that match it | Computed | A word match: a source matches when any word of the question is one of its search words. The match says nothing of whether the source is about the question |
| For each source: its id, its kind (approved answer or certificate), its subject and its text word for word | Raw | The library's record of each source |
| For each source: the date it was approved or issued, the role of its owner, its expiry date | Raw | Kept with each source. A library that holds no expiry date cannot give the next part |
| For each source: its search words | Raw | A list of words kept with each source, or your store's own index |
| For each source: in date or expired on the operator date, whether its expiry day is the operator date, and a sentence such as "expired on 31 Oct 2026" | Computed | The expiry date against today. A source is in date up to and including its expiry day |
| For each question: the count of matches and a sentence naming them, or a sentence that nothing matches | Computed | A count over the matches |
| The sentence that the match is by words alone | Raw | A fixed statement of the system |

## What the agent takes as given

The agent counts no days. Whether a source may be used rests wholly on the system's note of whether it is in date, and the cell that shows it is the system's sentence. The search must give every question of the tender in one answer, each with its matches whole, or the code step that checks the reads stops the run. Every answer the agent drafts is a source's own text, copied by code, so the library's text must be the approved wording itself. Where you do not return the sentences, change the code steps that check the answer and write the reply to build them from the expiry dates.

## What the save refuses

`save_tender_response` stores nothing and answers with a reason when:

- a mark is not one of the fixed choices;
- a question has no row, has two, or a row names a question the tender does not hold;
- a row names a source the library does not hold;
- a row marked answered, or answered on the source's expiry day, has no source or no answer text;
- a row not marked answered holds an answer text;
- a row marked disagree names fewer than two sources;
- an answered row rests on a source that has expired;
- a row marked answered rests on a source whose expiry day is the operator date, or a row marked answered on the expiry day names no such source;
- a row marked source expired names no source that has expired;
- the proposal is not the one the rows, the library and the tender call for: the source to renew; otherwise the two answers to settle; otherwise the questions no approved source answers; otherwise the source whose expiry day is the operator date; otherwise each answer to read before the tender closes;
- the system holds no such tender.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each response on the tender, with who wrote it, a time and a version number, and keeps earlier versions. It leaves the tender's status as it was and submits nothing. Choose where drafts live in your estate: a table beside the tender register, keyed by the tender. The desk reads them with `list_business_drafts`. Recording a submission (`submit_tender_response`) is for the bid manager by name, and the agent does not hold it.

## What reaches the model

One step calls the model. It is given the tender's id, each question's number and text, and for each question the sources the search matched, each with its id, kind, subject and text. The dates, the expiry, the in-date note, the owner's role, the buyer, the bid manager and the closing date are not sent. These reads hold no personal data. The approved answers are the operator's own commercial text.

## The largest piece of work

Small. A library of approved answers and certificates, each with its approval date, its owner and its expiry date, that can be searched for every question of a tender in one call and that marks each source in date against today. If tenders arrive as documents, splitting them into numbered questions is a second, separate piece.
