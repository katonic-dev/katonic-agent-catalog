# Regulatory Monitoring: what your systems must give

The simulated operator answers one read with every publication of both regulators of the last 30 days, whole, each already set against the date of the last run, with every date of its text picked out and counted from the operator date, and with a record of whether each regulator's feed was read. A regulator's website or feed gives none of that. It gives a title, a text and a date. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_regulatory_publications` | Read | A collector of the regulators' publications, with the GRC record of what the compliance officer has already dealt with |
| `get_regulatory_publication` | Read | The same collector, asked for one publication by its id |
| `list_obligations` | Read | GRC and obligations register |
| `save_regulatory_impact_note` | Draft | A store for drafts that you choose. A GRC tool may hold impact notes of its own |

## What `list_regulatory_publications` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each publication: id, regulator, the regulator's own reference, kind (circular, consultation paper, guidance or notice), date published, title, whole text, attachments | Raw | The regulator's publication as collected from its feed or website |
| The regulator's full name | Joined | Publication to the list of regulators |
| Where the compliance officer has dealt with it: the date, the obligations recorded against it and by whom | Joined | Publication to the compliance officer's record of review, by the publication's id |
| Whether it is noted, with a sentence | Computed | A rule on that record |
| The date published, written out, with the days from the operator date | Computed | A count of calendar days |
| Whether it was published after the last run or on or before it | Computed | A comparison with the date the run sends. A publication of the same day is on or before it |
| Every date in its text, each written out with the days from the operator date and a sentence | Computed | Dates picked out of the publication's text, then a count of days. A feed gives no such list |
| A sentence on its attachments, and a sentence for the whole publication | Computed | Written from the parts above |
| The window: the 30 days up to and including the operator date, the publications in it, newest first | Computed | A selection by date over the collected publications |
| For each regulator: whether its feed was read, and when | Raw | The collector's own log of each attempt |
| For each regulator: a sentence, and for a feed not read, that this does not mean it published nothing | Computed | A rule on the log |
| The regulators whose feed was not read, with none of their publications listed | Computed | A rule on the log, applied to the selection |
| The count published after the last run, and a sentence for the whole list | Computed | A count over the list |
| With one publication's id: that publication alone, whatever its age | Raw | The collector, asked by id |

## What `get_regulatory_publication` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The publication whole: id, regulator, reference, kind, date published, title, whole text, attachments | Raw | The regulator's publication as collected |
| The regulator's full name | Joined | Publication to the list of regulators |
| Where the compliance officer has dealt with it: the date, the obligations and by whom, and whether it is noted | Joined, then Computed | Publication to the record of review, then a rule on it |
| The date published and every date in its text, each with the days from the operator date | Computed | Dates picked out of the text, then a count of days |
| A sentence for the whole publication | Computed | Written from the parts above |

## What `list_obligations` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each obligation: id, what it says as one sentence, the rule it comes from (the regulator's reference and paragraphs), the regulator, its owner by role, the procedure that meets it | Raw | The obligations register |
| Each obligation's figures one by one: what, value, unit | Raw | The register, where it holds figures as fields. A register that holds only sentences needs them split out |
| The count of obligations, with a sentence | Computed | A count over the register |

The register says nothing about any publication. Which obligation a publication bears on is the model's reading, not the system's.

## What the agent takes as given

The agent works out no date and no count. Whether a publication came after the last run, whether it is already noted, every date of its text with its days, and whether each feed was read are the system's. Code writes a row marked noted earlier, and a row marked feed not read, from those fields alone, and writes every date in the note from the system's own sentences. Your layer returns the same marks and dates. Where you do not return the sentences, change the code steps that write the note and the reply to build them from the dates and the days.

## What the save refuses

`save_regulatory_impact_note` stores nothing and answers with a reason when:

- the date of the last run is not a date;
- the note holds no finding, or a mark or the proposal is not one of the fixed choices;
- the proposal is not the one the marks of the findings call for, the first that holds: check the regulator's own site, since a feed could not be read, where a row is marked feed not read; review the obligations the new publications bear on, where a row is marked bears on an obligation; look at the publications whose effect cannot be told, where a row is marked cannot be told; decide whether the register needs a new obligation, where a row is marked no matching obligation; decide whether to comment on the consultation, where a row is marked consultation only; otherwise nothing new to act on since the last run;
- an obligation named is not in the register;
- a finding names a publication the system does not hold;
- a row marked feed not read names something other than one of the two regulators.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each note in one list of impact notes, not on a publication, with who wrote it, a time and a version number, and keeps earlier versions. It leaves every publication and every obligation as it was: a saved note notes no publication. Choose where notes live in your estate: a table beside the obligations register, or a record of your GRC tool that only a draft may fill. The compliance officer reads them with `list_regulatory_impact_notes`, which can be narrowed to the notes of one run. Recording a publication as noted is `record_publication_noted`, a change for the named compliance officer. It is given to no agent.

## What reaches the model

One step calls the model. For each publication that is not already noted, it is given the id, the regulator, the reference, the kind, the title, the whole text, how many attachments it came with, and the system's sentence for each date of its text. It is also given the register: each obligation's id, what it says and its owner by role. The date published, the standing against the last run, the records of review, the status of the feeds, and the register's rules, procedures and figures are not sent. No customer's data is in any of it.

## The largest piece of work

A collector that reads each regulator's publications into one store, keeps a record of every attempt to read a feed, and picks out every date in a publication's text. Without the record of attempts, a feed that failed looks like a week with nothing published. The obligations register and the record of what the compliance officer has dealt with are smaller pieces, joined to the publications by id.
