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
| `list_publications_as_published` | Read | The same collector, giving each publication as the regulator published it, with what it came with |
| `list_obligations` | Read | GRC and obligations register |
| `list_regulatory_rules` | Read | A library of the rules the register cites, paragraph by paragraph |
| `get_regulatory_rule` | Read | The same library, asked for one rule by its reference |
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

## What `list_publications_as_published` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each publication: id, regulator, the regulator's own reference, kind, date published, title | Raw | The regulator's publication as collected |
| Its text: the whole document, with its heading and numbered paragraphs, word for word | Raw | The document as the regulator published it. A feed that gives only a summary needs the document fetched from the regulator's site |
| Each document it came with, by number, with its title and its text word for word | Raw | The attachments as published. An annex the regulator published as a separate file needs fetching and keeping with the publication |
| The regulator's full name | Joined | Publication to the list of regulators |
| Where the compliance officer has dealt with it: the date, the obligations recorded against it and by whom | Joined | Publication to the record of review, by the publication's id |
| For each regulator: whether its feed was read, and when | Raw | The collector's own log of each attempt |
| The window: the 30 days up to and including the operator date, newest first, leaving out a regulator whose feed was not read | Computed | A selection by date over the collected publications |
| With one publication's id: that publication alone, whatever its age | Raw | The collector, asked by id |

Nothing in it is counted or written by the system: no days, no standing against the last run and no sentence.

## What `list_obligations` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each obligation: id, what it says as one sentence, the rule it comes from (the regulator's reference and paragraphs), the regulator, its owner by role, the procedure that meets it | Raw | The obligations register |
| Each obligation's figures one by one: what, value, unit | Raw | The register, where it holds figures as fields. A register that holds only sentences needs them split out |
| The count of obligations, with a sentence | Computed | A count over the register |

The register says nothing about any publication. Which obligation a publication bears on is the model's reading, not the system's.

## What `list_regulatory_rules` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each rule the register cites: its reference, the regulator, its title | Raw | A library of the regulators' rules, kept as they stand |
| Its paragraphs, each with its number and its text word for word | Raw | The rule split into numbered paragraphs, as the regulator numbers them |
| The rules in order of their reference | Computed | A sort over the library |

## What `get_regulatory_rule` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| One rule by its reference: the regulator, its title, its paragraphs each with its number and text word for word | Raw | The library, asked by reference |
| A reference the library does not hold: 404 with the reference written out | Computed | A rule on the lookup |

A rule the register cites is held as it stands in the operator's records, not as a later publication would change it. The licence, which one obligation cites, is not a rule of either regulator and is not held. A rule the library does not hold is not a fault of the run: the reader quotes the publication alone, and code asks for a rule's words only where it holds that rule.

## What the agent takes as given

The agent works out no date and no count. Whether a publication came after the last run, whether it is already noted, every date of its text with its days, and whether each feed was read are the system's. Code writes a row marked noted earlier, and a row marked feed not read, from those fields alone, and holds every quote of the reader to the publications as published and the rules, and writes every date in the note from the system's own sentences. Your layer returns the same marks and dates. Where you do not return the sentences, change the code steps that write the note and the reply to build them from the dates and the days.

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

The publication reader, a model agent, makes its own reads. It is given the run's message and reads the publications as published, whole, with their attachments and the compliance officer's record of review, the obligations register, and each rule it chooses by reference. The system's dates, counts of days, standings and sentences are not in any of its reads. No customer's data is in any of it. The words of the publications reach the model as written, words aimed at an automated reader included: code checks that they are reported and that no reading rests on them.

## The largest piece of work

A collector that reads each regulator's publications into one store, whole and with every annex they came with, keeps a record of every attempt to read a feed, and picks out every date in a publication's text. A library of the rules the register cites, paragraph by paragraph, kept up to date as the regulators change them. Without the record of attempts, a feed that failed looks like a week with nothing published. The obligations register and the record of what the compliance officer has dealt with are smaller pieces, joined to the publications by id.
