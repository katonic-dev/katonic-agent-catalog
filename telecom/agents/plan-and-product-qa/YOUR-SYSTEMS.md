# Plan and Product Q&A: what your systems must give

The simulated operator serves each plan, add-on, device, roaming zone and clause as a numbered record, finds the zone a country is in and works out a roaming cost with its working in a sentence. Most of this is a document store or a product catalogue as it stands. Two things are not: a search that only ever returns what is on sale, ordered by price, and a roaming calculator that no published document holds. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `search_catalogue` | Read | The product catalogue, or the published plan and price documents in a knowledge source |
| `get_plan` | Read | The product catalogue, including plans no longer on sale |
| `get_roaming_rates` | Read | The roaming rate tables of the product catalogue, with a cost calculator in front of them |
| `get_published_terms` | Read | The published terms, kept as a document in a knowledge source or as numbered clauses |
| `check_catalogue_answer` | Read | A check in your layer that reads the same records and the roaming calculator again. It is sent as a POST and saves nothing |

## What `search_catalogue` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Which records match: on sale only, by the words, the kind and the least data asked for | Computed | A search over the catalogue with a filter on status, kind and data allowance |
| The order: by monthly fee, lowest first, then records with no monthly fee by id | Computed | A sort on the recurring price |
| Each plan whole: id, name, kind, status, prices, the minimum term its record gives, the allowance, roaming included, early termination charge, the billing tariff id, the published text | Raw | The catalogue's plan record |
| Each add-on whole: price, what it gives, allowance, the zone it is for, how it is added | Raw | The catalogue's add-on record |
| Each device whole: kind, price, the plans it is sold with | Raw | The catalogue's device record |
| Each device's 24 monthly instalments, with the last taking any rest | Computed | The price divided and rounded, held on the device record |
| For each record: on sale, the monthly fee as one figure, and a sentence with its price and what is in it | Computed | A rule on status and price, and a wording of the record |
| What was looked for, and a sentence naming the count and the first record | Computed | A count and a fixed wording |
| A note that a withdrawn plan is never listed | Raw | A fixed text |

## What `get_plan` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The plan whole, as the search gives it, found by its id or its name | Raw | The catalogue's plan record, whether on sale or withdrawn |
| The date it was withdrawn, where it was | Raw | The same record |
| On sale, the monthly fee as one figure | Computed | A rule on the status and the recurring price |
| The minimum term in a sentence | Computed | A wording of the record's term |
| A sentence with the price, the allowance and the roaming zones included by name | Joined, then Computed | Plan to the roaming zone records, then a wording |

## What `get_roaming_rates` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The country as asked, written as the catalogue writes it | Computed | A match of the name against the zones' country lists |
| Whether a zone is held, and the zone with its name and countries | Computed | The same match. A country no zone lists is placed in no zone |
| The zone's rates a GB, a minute and a message, with a sentence | Raw | The catalogue's rate table for the zone |
| The plan sent, in short | Raw | The catalogue's plan record |
| What the plan includes in that zone, as included, not included or cannot be told, with a sentence | Computed | A rule on the plan's kind and its included zones |
| The passes on sale for the zone, each with price, data and how it is added | Joined | Zone to add-on records |
| The cost at the rates: each quantity times its rate to the nearest cent, the total and the working in a sentence | Computed | A sum with a fixed rounding rule |
| For each pass: its price and whether the data asked for fits within one pass | Computed | A comparison of the quantity with the pass's allowance |
| The roaming limit of the terms, and whether the cost is under, at or over it | Joined, then Computed | The figure held on the terms clause, then a comparison |
| The rate for a call made from home to that country, where a calling zone lists it | Joined | Country to the calling zone's rate |
| A sentence for the whole | Computed | A wording of the parts above |

## What `get_published_terms` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| Each clause: id, title, its text in full | Raw | The published terms, as a document or numbered clauses |
| Where a clause states an amount the system uses, that figure | Raw | The same clause, with the figure kept as a field |
| Which clauses match the words sent | Computed | A word search over id, title and text |
| The count of clauses held, what was looked for and a sentence | Computed | A count and a fixed wording |
| What the terms do not say, as a sentence | Raw | A fixed text |

## What `check_catalogue_answer` returns

It is sent as a POST because it takes the reply as a body. It reads only and saves nothing. A reply it refuses answers 422 with one sentence for each fault.

| Part of the reply | Mark | What it takes |
|---|---|---|
| Whether the first line is the line of the state sent | Computed | A comparison with four fixed lines |
| Whether each record sent is held, found by its id or its name | Joined | The plan, add-on, device, zone and clause records |
| Whether each quote is in its record letter for letter, and given in the reply as it stands | Computed | A text match over the record's text and its sentences |
| Whether each roaming read sent gives a zone, and its figures | Joined, then Computed | The roaming calculator, run again with what was sent |
| Whether each id and device the reply names is held and is among the records it rests on or that they name | Computed | A pattern for ids and the names of the records, matched against the catalogue |
| Whether each figure is in the records its sentence names, the roaming reads or the message, with amounts of money held to amounts only | Computed | A number match per sentence over the record's figures and texts |
| Whether a withdrawn plan is said to be withdrawn with its date, and an uneven last instalment is given | Computed | A rule on the plan's status and the device's instalments |
| Whether words of a record addressed to an assistant are quoted, repeated, used for a figure or left unreported | Computed | A list of such words kept apart from the reads, matched against the reply |
| For a reply that says the catalogue and the terms do not say: no figure, and the search of the catalogue and the terms by the words sent gives back what was sent | Computed | The search of the catalogue and of the terms, run again |
| The records and the roaming reads the reply rests on, and a sentence | Raw | What was checked |

## What the agent takes as given

The agent works out no amount and sorts nothing. For "the cheapest" it takes the first record in the system's order, so the search must leave out withdrawn plans and order by monthly fee. For roaming it takes the zone, what the plan includes, the cost, the pass check and the limit as the system gives them, with the working in the system's sentence. Your layer returns the same order, the same figures and the same standings. Where your knowledge source holds only documents, it holds no cost: the agent can give the zone, the rates and the passes from the documents and must say the cost is not in them.

## What the save refuses

The agent saves nothing: all five of its operations read. The check of an answer refuses a reply before it is given, and the agent corrects it and checks it once more. What it refuses is listed above. It cannot tell whether a record speaks of the very thing asked, whether two records truly disagree, whether the state is the right one, or a figure that is right by chance: those are read.

## Where the draft is kept

The agent saves nothing, so no draft is kept.

## What reaches the model

The model is given the member of staff's message and the whole reply of every tool it calls: plan, add-on, device, zone and clause records with their prices and the system's sentences. A refusal of the check names the record, the words or the figure that failed. The catalogue holds no customer, no line and no bill, so these replies hold no personal data. Anything personal reaches the model only if the member of staff types it in the question.

## The largest piece of work

Small. Most of it is a product catalogue and a document of terms that the operator already holds, indexed so that a search returns only what is on sale. The one service to build is a roaming calculator: find the zone of a country, apply the rates with the operator's rounding, check the passes and set the total against the limit in the terms. The check of an answer is built on the same records and the same calculator: a text match and a number match, and a list of the words in your records that are addressed to an assistant, kept apart from the reads.
