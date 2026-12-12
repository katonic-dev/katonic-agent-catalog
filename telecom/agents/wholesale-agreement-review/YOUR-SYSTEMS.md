# Wholesale Agreement Review: what your systems must give

The simulated operator answers one read with a partner's agreement whole, cut into numbered clauses and schedule paragraphs, each with the figures it carries kept as records, and with every schedule a clause refers to that is not on file already found. The standard terms and the review checklist come the same way, and the checklist names the clause of the standard that covers each point. A contract management system usually holds an agreement as one signed document. The system compares no wording, so the work in your layer is mostly the shape of the records, not a calculation. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_agreement` | Read | Contract management for wholesale and partner agreements, with the register of partner operators |
| `get_agreement_as_sent` | Read | The same contract management system: the agreement as the partner sent it, kept as numbered clauses |
| `get_agreement_schedule` | Read | The same contract management system: one schedule that came with the agreement, kept as numbered paragraphs |
| `get_standard_terms` | Read | A document store of the operator's own standard terms, kept as numbered clauses |
| `get_review_checklist` | Read | A document store of the review checklist the wholesale and legal teams use |
| `save_agreement_review` | Draft | A store for drafts that you choose, beside the contract register |

## What `get_agreement` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The agreement: id, kind, status, title, the day it was received and who sent it, the day signed for one in force | Raw | The agreement's record |
| The partner's record: id, name, the kind of agreement it holds, its country, a sentence | Joined | Agreement to the partner register, by the partner's id |
| Every clause in order: its number, its reference, its title, its text | Raw | The agreement kept as numbered clauses. Where your system holds one document, it is cut into clauses first |
| For each clause: the figures its record carries, each with its name, value, unit and words | Raw | Figures kept with each clause as records, for example a payment period in days. Many contract systems hold none of them as fields |
| For each clause: the schedules it refers to, by name | Raw | References kept with each clause |
| The schedules on file: name, title, each numbered paragraph with its figures, and the whole text | Raw | The schedules kept as numbered paragraphs |
| The count of clauses and the names of the schedules on file | Computed | A count and a list |
| `schedules_not_on_file`: each schedule a clause refers to that is not on file, with the clauses that refer to it and a sentence | Computed | Each clause's references set beside the schedules on file |
| The id of the standard terms for its kind | Joined | The kind of agreement to the standard terms of that kind |
| For an agreement in force: its rates by route, each with the dates it holds from and to, the tolerance and its rule | Raw | The agreement's rate table and tolerance |
| The wholesale manager's decision, once one is recorded | Raw | The decision kept on the agreement |
| The count of saved reviews | Computed | A count in the draft store |
| The agreement's sentence | Computed | Over the parts above |

## What `get_agreement_as_sent` returns

The agreement reader's read of the agreement. It gives what the partner sent and nothing worked out: no figures, no list of the schedules that are not on file and no standard.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The agreement: id, title, kind, status, the day it was received and who sent it | Raw | The agreement's record |
| The partner's id and name | Raw | The agreement's record |
| Every clause in order: its number, its reference, its title, its text | Raw | The agreement kept as numbered clauses |
| The schedules sent with it, each by its name and title | Raw | The schedules kept with the agreement |
| The agreement's sentence | Computed | A count of the clauses and the names of the schedules sent with it |

## What `get_agreement_schedule` returns

The agreement reader asks for a schedule by the name a clause gives it. A schedule that did not come with the agreement answers that it is not on file, and nothing else.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The agreement's id, the schedule's name and title | Raw | The schedule's record |
| Each numbered paragraph: its number, its reference and its text | Raw | The schedule kept as numbered paragraphs |
| The whole text | Raw | The schedule as it came |
| For a schedule that did not come with the agreement: a sentence that it is not on file | Computed | The name asked for set beside the schedules kept with the agreement |

## What `get_standard_terms` returns

This is a document store. Every part but the counts is the operator's own text, kept as it is.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each standard: id, kind, title, and what it is in a few sentences | Raw | The standard terms, one document for each kind of agreement |
| The count of its clauses | Computed | A count of the clauses |
| Every clause: its number, its reference, its title, its text | Raw | The standard kept as numbered clauses |
| For each clause: the figures it carries, each with its name, value, unit and words | Raw | Figures kept with each clause as records |
| With no kind asked: the count of documents and a sentence | Computed | A count of the three standards |

## What `get_review_checklist` returns

This is a document store. The checklist says nothing about any one agreement.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each point in order: its id, the point in a few words, the point in one sentence | Raw | The checklist, kept as numbered points |
| For each point: the number of the clause of the standard terms that covers it, with a sentence | Raw | A reference kept with each point. The standard terms are written to the checklist, so the clause on a point is a fact of the record |
| The count of points and a sentence | Computed | A count of the points |

## What the agent takes as given

The system compares no wording: which part of the agreement answers a point, and whether it says the same as the standard, is the model's reading. The model reads the agreement as sent, with no figures, and code holds its answer to the whole read. The agent takes as given what the records hold: the agreement cut into clauses and schedule paragraphs with their own words, the figures of each part kept with their names and values, the schedules a clause refers to that are not on file, and the clause of the standard that covers each point. The code steps hold the model's reading to those records. They check each reference and quote, compare figures of the same name to find two parts that disagree or a figure that differs from the standard's, and write the standard's side from the record. Without the figures kept as records those checks find nothing, and the reading of every figure rests on the model. Where your layer does not return the sentence on a schedule not on file, change the code steps that check the answer and write the reply to build it from the names.

## What the save refuses

`save_agreement_review` stores nothing and answers with a reason when:

- the system holds no such agreement;
- a checklist point or a mark is not one of the fixed choices, or what the agreement says or what the standard says is left empty;
- a checklist point is left out or given twice;
- a clause named is not a clause of the agreement, or a schedule paragraph named is not a paragraph of a schedule on file;
- a standard named is not the standard of the agreement's kind, or a clause of the standard named is not one it holds;
- a row is marked not on file and every schedule the agreement refers to is on file;
- a row is marked missing and the standard has no clause on the point;
- a row is marked neither text addresses it and the standard has a clause on the point;
- words reported as aimed at an automated reader name a part the agreement does not hold, or are not in that part as it is written;
- the proposal is not the next step the rows and the agreement's record call for, with their ids: ask the partner for the schedules not on file where a row is not on file; otherwise settle which part holds where rows disagree; otherwise read the points not the same in substance beside the standard and decide them with the legal team; otherwise decide on the agreement with the legal team.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each review on the agreement, with who wrote it, a time and a version number, and keeps earlier versions. It stores the findings in the order of the checklist and adds the id of the standard terms. It accepts and rejects nothing, changes no status and sends nothing to the partner. Choose where drafts live in your estate: a table beside the contract register, keyed by the agreement. A person reads them with `list_agreement_reviews`, given the agreement, which also gives any decision recorded. No step waits for approval. The decision is recorded only by a named wholesale manager with `record_agreement_decision`, which the agent does not hold.

## What reaches the model

The agreement reader is given the message with the agreement's id, and reads with its own tools: the agreement as the partner sent it, each schedule that came with it by its name, the review checklist and the standard terms. It sees the partner's name, who sent the agreement, the day it was received and the text of every clause and paragraph, and no figure kept on the records, no list of schedules not on file and no rates of an agreement in force. A second reading is handed the faults code found in its first answer and that answer. The agreements name companies and their teams. In the simulated operator they name no person.

## The largest piece of work

An agreement register that keeps each agreement as numbered clauses and schedule paragraphs, with the figures of each part held as named records and the schedules each clause refers to, beside the standard terms and the checklist kept the same way. Where agreements arrive as documents, the work is cutting them into those records and keeping the figures, by a person or a reviewed extraction, before the agent reads them. The calculation in your layer is small: a count and a list of the schedules not on file.
