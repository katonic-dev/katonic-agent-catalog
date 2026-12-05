# Runbook Q&A: what your systems must give

The simulated operator serves the runbooks and equipment manuals as numbered sections, each section marked where it describes a step that interrupts a service, and each runbook with the alarms' specific problems it is written for. Its search returns each matching document whole, says which words and which sections matched, and puts the runbooks written for the specific problem first. A document store holds the same texts as documents. It may not keep the sections apart, the interrupting steps as a mark, or the specific problems as a field. This page lists what the reads return, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `search_runbooks` | Read | A document store or knowledge source that holds the operator's runbooks and equipment manuals, with its search |
| `get_runbook` | Read | The same document store, asked for one runbook |
| `get_manual_section` | Read | The same document store, asked for one manual or one section of it |

## What `search_runbooks` returns

This read searches documents. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each matching document: id, kind (runbook or manual), title and version | Raw | The document in the store |
| For a runbook, the sentence that says when it applies, and the alarms' specific problems it is written for | Raw | The runbook, with the specific problems held as a field beside it |
| For a manual, the sentence on what it describes, and the model of equipment | Raw | The manual |
| Every section, with its number, heading and text | Raw | The document, kept as numbered sections |
| For each section, whether it describes a step that would interrupt a service | Raw | A mark on the section. In a plain document it is a sentence the section ends with |
| For each document, the count of sections, the sections that interrupt a service, with a sentence | Computed | A count and a list over the marks |
| For each document, how it matched (written for the specific problem, or words), the words matched and the sections that hold them | Computed | The search: the specific problem matched exactly against the runbook's field, the words matched one by one, a plural finding its singular |
| The order: documents written for the specific problem first, then those that hold the most words | Computed | A sort over the matches |
| What was searched for: the words used and the small words left out, and the words no document holds | Computed | A split of the question's text against a list of small words |
| A sentence on what the library holds | Raw | Fixed text of the operator |
| A sentence on what was found, or that no runbook is written for the specific problem, or that nothing matched | Computed | Written from the matches |

## What `get_runbook` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The runbook's id, title, version, the sentence that says when it applies, and the specific problems it is written for | Raw | The runbook in the store |
| Every section in order, with its number, heading and text | Raw | The same runbook |
| For each section, whether it describes a step that would interrupt a service | Raw | A mark on the section |
| The count of sections and the sections that interrupt a service, with a sentence | Computed | A count and a list over the marks |

## What `get_manual_section` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The manual's id, title, model and version | Raw | The manual in the store |
| With a section asked for: its number, heading, text and whether it interrupts a service | Raw | The same manual |
| With a section asked for: how to cite it, and the numbers and headings of the manual's other sections | Computed | An index over the manual's sections |
| With no section asked for: the sentence on what the manual describes, and every section in order | Raw | The same manual |
| With no section asked for: the count of sections and the sections that interrupt a service, with a sentence | Computed | A count and a list over the marks |

## What the agent takes as given

The agent works out no figure. Every number of minutes, hours and degrees in its answer is the document's own, and it names the document and the section after every statement. It takes the search's word on which runbook is written for an alarm's specific problem, and it takes the mark on a section as the sign of a step that interrupts a service. Where a runbook and a manual give different figures, the store returns both as written and neither is corrected. Your layer returns the sections with their numbers and the two marks. Where your store holds plain documents, the agent has to read the specific problems and the interrupting steps from the text, and the tests show whether it does.

## What the save refuses

The agent saves nothing: all three of its operations read.

## Where the draft is kept

The agent saves nothing, so there is no draft to keep.

## What reaches the model

The model is given the engineer's message and the whole reply of every tool it calls: whole runbooks and manuals, with every section. The replies hold procedures and figures for equipment, and no customer names, account details or call transcripts.

## The largest piece of work

The work is small: a document store that keeps each runbook and manual as numbered sections. Two fields beside the texts make the agent's reads exact: the alarms' specific problems each runbook is written for, matched exactly by the search, and a mark on each section that describes a step that interrupts a service.
