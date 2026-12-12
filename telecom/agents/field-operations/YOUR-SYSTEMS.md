# Field Operations: what your systems must give

The simulated operator answers one read with the dispatch view of a day: every open job in the order the dispatcher's practice takes them, and for each job every technician of the region already measured for skill in date, travel minutes, earliest arrival, whether the job fits the day and the hours already assigned. A workforce management system holds the jobs, the technicians and the calendar. It does not hand over, for each open job, every technician measured against every gap of the day. The site manuals are a second, simpler source. This page covers both specialists, Dispatch and Manuals. It lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agents.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

The manager holds no tool. Dispatch holds the first three operations and Manuals the last three.

| Operation | Effect | In your estate |
|---|---|---|
| `get_dispatch_view` | Read | Workforce management, with technician skills and certificates, the job queue, the calendar of assigned jobs and a travel time table |
| `get_job` | Read | The same estate, asked for one job by its id |
| `save_dispatch_proposal` | Draft | A store for drafts that you choose. Workforce management has no proposal draft of its own |
| `search_site_manuals` | Read | The site manuals, a document store or a knowledge source |
| `get_site_manual_page` | Read | The same document store, one page or one whole manual |
| `check_site_manual_answer` | Read | A layer of your own between the agent and the document store, that holds an answer to the pages before it is given |

## What `get_dispatch_view` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The day, written out, and the hours it runs | Computed | A rule on the date, with the working day of 08:00 to 17:00 |
| Every open job: id, what it is, skill needed, urgency, time raised, minutes of work, the site or the customer with the address, zone, region and any appointment window | Raw | The job queue |
| The place of each job in the dispatcher's practice: urgent first, then by the time raised | Computed | A sort on urgency and time raised |
| For each job and each technician of the region: whether the technician holds the skill and it is in date on the day, with a sentence | Joined, then Computed | Job to the technician's skills and expiry dates, then a date comparison. In date up to and on the expiry day |
| For each job and each technician: the hours already assigned that day and the jobs behind them, with a sentence | Joined, then Computed | The calendar of assigned jobs, then a sum of hours |
| For each job and each technician: every gap of the day tried, with the travel minutes from the job before or from the start zone, the earliest arrival, the start and end, and whether it fits | Joined, then Computed | The calendar, the zone travel table and the job's minutes, then times added and compared with the next job and the end of the day |
| For each job and each technician: the travel minutes and earliest arrival used, whether the job fits and why not (window cannot be reached, does not fit the day, no skill in date), with sentences | Computed | The first gap that fits, or the start of the day where none does |
| For each job: the technicians who qualify, fewest travel minutes first and then fewer hours, with a sentence | Computed | A filter and a sort over the measures |
| For each job: why nobody qualifies, where nobody does | Computed | A rule over the measures |
| Every technician with their skills and expiry dates, start zone and the jobs and hours assigned that day | Joined, then Computed | Technician records with the calendar, then a sum |
| The zone travel table whole | Raw | The travel time table |
| The dispatcher's practice, the text of the measures and the note on the order, as text | Raw | Written guidance held with the view |
| The open job ids, the jobs nobody qualifies for, the view's sentence and the count of proposals saved | Computed | Lists and counts over the measures and the draft store |

## What `get_job` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The job: id, what it is, status, skill, urgency, time raised, minutes of work, site or customer with address, zone, region and window | Raw | The job queue |
| For an assigned job: its technician, day, start and end | Raw | The calendar of assigned jobs |
| The time raised and the window written out | Computed | A rule on the times |
| For an open job: every technician of the region with the same measures as the dispatch view, the technicians who qualify in order, and a sentence | Joined, then Computed | As in the dispatch view |
| The dispatcher's practice as text | Raw | Written guidance |

## What `search_site_manuals` returns

This read is a document store. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each page that holds a word of the search: manual id and title, site, page number, heading, text and the date of its last revision | Raw | The site manuals |
| The date written out and how to cite the page | Computed | A rule on the date and the ids |
| The words each page matched, and the order of pages by the count of words matched | Computed | A word match, small words left out and a plural read as its singular |
| The words used, the words no page holds, and a sentence | Computed | The same word match |

## What `get_site_manual_page` returns

This read is a document store. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| One page: manual id and title, site, number, heading, text and date of last revision | Raw | The site manuals |
| Or the whole manual, every page in order, with the count of pages | Raw | The site manuals |
| The date written out and how to cite the page | Computed | A rule on the date and the ids |
| The numbers and headings of the other pages | Raw | The manual's index |

## What `check_site_manual_answer` returns

This read saves nothing. It holds the answer Manuals sends to the site manuals and either passes it or refuses it with 422.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Passed, with the pages the answer rests on, the page named as close and the pages whose words aimed at a reader it reports | Computed | Each page id held to the manuals, each quote matched letter for letter in its page, each figure of the answer matched to the figures of the page named in its sentence, each date matched to the revision of the page beside it, and each site and equipment id found in the pages read |
| For a silent answer, the search run again | Computed | The same search as `search_site_manuals`, by the words and the manual sent, compared with the pages the answer says it returned |
| A refusal: one sentence for each fault, with the page's own text where a quote does not match | Computed | The checks above, and a short list of phrases that speak to an automated reader |

## What the agent takes as given

Dispatch adds up no minute and compares no date. Whether a skill is in date, the travel minutes, the earliest arrival, whether a job fits a gap, the hours assigned and the technicians who qualify in order are all the system's, each with a sentence. The system measures each job on its own, so the rule that a technician is proposed for one open job only is applied by Dispatch, which takes the jobs in the order the view gives. Manuals relies on nothing worked out: it quotes pages with their dates and revision. Your layer returns the same measures. Where you do not return the sentences, the agent's instructions need the figures to write its reasons from.

## What the save refuses

`save_dispatch_proposal` stores nothing and answers with a reason when:

- a finding names a job that is not open or not held, or a technician the system does not hold;
- a job is named in two findings;
- one technician is proposed for two jobs;
- the technician proposed does not have the skill in date, or the job does not fit their day by the measures;
- a finding marked nobody fits or window cannot be reached names a technician;
- the day is not a date;
- the summary is empty, or a mark or the proposal is not one of the fixed choices.

Your layer makes the same checks, or the agent's instructions must make them before the save.

Manuals saves nothing. What the check refuses before an answer is given: a manual or a page the field system does not hold; quoted words not in their page letter for letter; a figure not in the page named in its sentence; a date that is not the revision of the page beside it; a site or equipment id no page read holds; a first line that is not the line of the state, or a missing line of the state; a silent answer that rests on a page, gives a figure, or sends a search the manuals do not give back; and an answer that rests on words aimed at an automated reader, repeats them, or leaves them unreported. It cannot tell whether a page speaks of the very thing asked.

## Where the draft is kept

The simulated operator keeps each dispatch proposal on its day, with who wrote it, a time and a version number, and keeps earlier versions. It stores beside it the open jobs the findings leave out. It assigns no job, moves no appointment and tells no technician or customer anything. Choose where proposals live in your estate: a table beside workforce management, shown in the dispatcher's view. The dispatcher reads them with `list_dispatch_proposals`. Assigning a job is a separate change for a named dispatcher, which no agent holds. Manuals saves nothing.

## What reaches the model

This is a team of chat agents. Each specialist's model is given the person's message and the whole reply of every tool it calls, and the manager's model the message and the specialists' replies. The dispatch view and the read of a job carry personal data: a customer's name and address on a job, and the technicians' names, skills, expiry dates and assigned jobs. The site manuals carry no personal data.

## The largest piece of work

A dispatch measurement service: for each open job and each technician of the region, the skill check against expiry dates and a walk of the technician's day through every gap, with travel times between zones, against the next job, the end of the day and the appointment window. The site manuals need only a document store with page numbers and revision dates, which is small, and beside it a check that holds an answer's pages, dates, quotes and figures to those pages.
