# Policy and Procedure Q&A: what your systems must give

The simulated operator serves the five staff policies as numbered sections, with a search that returns each matching policy whole and says which words it found in which sections. An operator keeps its staff policies as documents. Little here is worked out: the agent reads the sections itself and decides which one speaks of the question. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `search_policies` | Read | A document store or knowledge source that holds the staff policies, with its search |
| `get_policy_section` | Read | The same document store, asked for one policy or one section by its id and number |
| `check_policy_answer` | Read | A check you build over the same document store, that holds an answer to the sections before it is given. It is sent as a POST and saves nothing |

## What `search_policies` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each matching policy: id, title, the team that decides a case under it, its owner by role, its purpose in one sentence, its version | Raw | The policy document's own heading and section 1.1 |
| Every section of each matching policy, with its number, heading and text | Raw | The policy document, held as numbered sections |
| The count of sections, and how to cite a section | Computed | A count, and a fixed pattern on the id |
| The words used, and the small words left out | Computed | The search's handling of the question |
| For each policy: the words it holds, and the numbers of the sections that hold them | Computed | The search index. A plural finds its singular, and any one word matches |
| The order: the policies that hold the most of the words first | Computed | A ranking by the count of words matched |
| The words no policy holds | Computed | The words used, less the words matched |
| A sentence naming the five policies, and that there is no other | Raw | A fixed statement of what the library holds |
| A sentence for the whole search | Computed | Written from the parts above |

## What `get_policy_section` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| With no section asked: the whole policy, as the search gives it | Raw | The policy document |
| With a section: the policy's id, title, deciding team and version | Raw | The policy document's heading |
| The section's number, heading and text | Raw | The policy document |
| How to cite it, for example POL-12 section 3.2 | Computed | A fixed pattern on the id and number |
| The numbers and headings of the policy's other sections | Raw | The policy document's structure |

A policy or a section the store does not hold answers 404 with the sections the policy has.

## What `check_policy_answer` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Passed, with the sections the answer rests on, each as POL-12 section 3.2 | Computed | Each id and number held to the store, each quote found letter for letter in its section |
| The sections reported as words aimed at an assistant | Computed | A short list of words that show a section is written to an assistant, matched on the section's text |
| A sentence for the state, and that nothing was saved | Computed | Written from the parts above |
| A refusal: 422 with one sentence for each fault, naming the section, the words or the figure that failed | Computed | Every figure of the answer set against the figures of the words quoted and of the question, the first line set against the state, a silent answer's search run again |
| The points where two policies say different things, as POL-15 section 2.1 and POL-12 section 5.3 on a gift from a supplier | Raw | A list the compliance team keeps of the differences it has recorded and not yet settled |

It cannot tell whether a section speaks of the very thing asked, or whether two sections disagree that the list does not hold.

## What the agent takes as given

Very little. The agent is told that sharing a word with a question does not make a policy about it, so it reads the sections and does not rely on the words matched. It takes as given only that a section is returned whole with its number, that section 1.1 of each policy names the deciding team and that section 1.2 says who settles a disagreement, and that a word the search reports as held by no policy is held by none. Every figure in a reply is the policy's own. Where your store returns passages and not numbered sections, the citations depend on the section number being in the passage.

## What the save refuses

The agent saves nothing: all three of its operations read. The check refuses an answer before it is given, as above.

## Where the draft is kept

The agent saves nothing, so there is no draft to keep.

## What reaches the model

The model is given the member of staff's message and the whole reply of every tool it calls, a refusal of the check included. A search returns each matching policy whole, with every section. The policies hold no customer's data. A message may name a customer, an account or a bill, as in a question about a particular case, and that reaches the model as it was typed.

## The largest piece of work

Small. It is a document store that holds the five policies with their section numbers intact, and a search over it that returns whole policies or whole sections. Keeping the numbers in the stored text matters most, because every statement of a reply cites one. The check is the next piece: it needs the sections as text by id and number, the list of recorded differences, and the same search the agent uses.
