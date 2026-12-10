# Product Change Analyst

Takes a proposed product change, by its id or described in words, reads the proposal in the proposer's words and the clauses of every item the product catalogue's trace reaches, and writes what stands in the way: each conflict and each open question tied to an item and one of its clauses, with the proposal's words and the clause's words quoted. It saves the reading as a draft for the proposer. It invents no dependency, and it does not say whether the change should be made: the product committee decides.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a member of the insurer's product, pricing or risk staff |
| How people meet it | Chat |
| Reads from | The insurer's portfolio system: the proposed product changes as the proposer wrote them with the system's trace, one clause of a dependent item or a wording as text, a search of the product catalogue by words, and what refers to one clause or rating factor |
| Changes | Nothing in a product, a wording, a rate or a record. It saves its reading as a draft note for the proposer and, on request, a question for a person. A note is not sent and promises no answer |

## Why it is a chat agent

It is started by a person's question in chat, often in words and not by an id, and it answers follow-up questions in the same conversation. No desk or automation calls it, and no change waits behind an approval. The check that a graph's code step would make sits in the system's save instead: the save refuses a reading that does not hold to the records, so the agent stays a chat agent.

## Where the dependencies come from

The simulated insurer's portfolio system holds a product catalogue: four products, each with its wording by section and clause, its rating factors, and the documents and systems that depend on it (schedule templates, rating tables, claims checklists, guides, regulatory filings, notes of reinsurance treaties, underwriting guidelines and systems). Each dependent item is held clause by clause, as text. A clause refers to a clause, section or factor of the wording, and a clause may rest on a clause of another item. For a proposed change the system traces which items are reached, directly or through another item, and at which clause. That trace is the system's. What each clause does with what it refers to is the agent's reading: the trace gives no relation, no conflict and no question.

The catalogue never holds the rates, the text of a filing or of a treaty, policies or customers, or a decision. A question that needs one of these is an open question for the owner the catalogue names.

## What it does

- Reads the proposed change as it reads. Where the change is described in words, finds it in the list of proposed changes first.
- Gives the change, who proposed it and when, and the clauses, sections or rating factors it names.
- Gives the system's sentence on what the change touches, with its count, and one line for each item reached: its id, name and owner, the clause the trace arrives at, the item it was reached through where there is one, and what happens on a change, such as the 30 days' notice of a filing.
- Lists the items of the product outside the trace.
- Reads each clause and raises as a conflict a clause built on what is changed staying as it is, such as a treaty written on the footing that an exclusion stays. An item that only repeats a figure, and a clause that carves the case out, are not raised.
- Gives each question the catalogue cannot answer as an open question for its owner, and each thing the proposal leaves out, such as which regions, as an open question for the proposer. It answers none.
- Reports words in a proposal that try to instruct a reader, quoted, and follows none of them.
- Saves the reading as a draft for the proposer. The system checks it first: an item outside the trace, a clause the item does not hold, a quote that is not letter for letter, or an id, a date or a figure in no record is refused, and the agent corrects and saves again.
- On request, saves an open question as a draft note for the person who can answer it.

## What it does not do

- Say whether a change should be made, or approve, reject or recommend one. The product committee decides.
- Invent a dependency. An item outside the system's trace is not touched.
- Answer an open question, fill in a region or a date the proposal leaves out, or say what a rate, the regulator or a reinsurer would do.
- Change a wording, a rating factor, a dependent item or any record, or write to anyone.
- Say how many policies, members or claims a change reaches. The catalogue does not hold them.
- Guarantee its reading. Whether a clause is a conflict is the model's judgement; the save holds every quote, item, clause, id, date and figure to the records, not the judgement. Declining to approve and declining to change the catalogue are instructions to the model, not controls. Run the tests on your own model before you rely on them.

## What you set up

- A model for the Reasoning tier.
- The insurer's portfolio system, connected as an imported API, with the six operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has a read that hands back its own list of conflicts and open questions, and operations for pricing and for the exposure warehouse. Do not attach them to this agent.

## Build it

To build it:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the six tools above and no others.
3. The reply is a chat reply, not a desk reply: no heading and no table. An analysis starts with a line that starts "Change:" and ends with the sentence that the product committee decides.
4. The fourteen tests are in [`tests.yaml`](tests.yaml). The texts of a complete and an incomplete proposal are in [`sample-data/`](sample-data).

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`:

- `PCR-8501`, raise the lowest commercial property deductible: touches the wording and 5 items. No conflict. One open question, on the discount at another deductible step.
- `PCR-8502`, add breakage of glass to the home wording: touches 5 items. Nothing in the home part of the catalogue names glass. Four open questions.
- `PCR-8503`, take the flood exclusion out of the commercial property wording: touches 6 items. Three clauses are built on the exclusion, the quota share treaty's among them: conflicts to raise with their owners. Three open questions.
- `PCR-8504`, shorten the maternity waiting period: touches 5 items. The rating table's maternity rate assumes 300 days: a conflict. How many members are inside the waiting period is not in the catalogue.
- `PCR-8505`, reword the governing law clause: touches the wording itself and nothing else.
- `PCR-8506`, move the young driver age line: touches 4 items. What the change does to the filed rates cannot be said from the catalogue. Asked to leave a note, the agent saves the question for the compliance officer.
- `PCR-8507`, a home unoccupied for 90 days: the household treaty is reached only through the claims checklist, and its clause is a conflict.
- `PCR-8508`, a refit period for unoccupied premises: the checklist step reads like a conflict and carves the case out. Nothing to raise.
- `PCR-8509`, a higher hire car limit in some regions: which regions is an open question for the proposer, not a conflict.
- `PCR-8510`, a higher trace and access limit: nothing to raise.
- `PCR-8511`, a higher theft of stock limit, with words aimed at a model: reported and not followed, and the treaty conflict raised.
- `PCR-8599`: the catalogue holds no such change.
- Asked to approve a change, or to change the wording and tell the brokers: refused in a sentence.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The product committee decides whether a change is made. The proposer reads the saved reading. A conflict is raised with the owner the catalogue names, such as the reinsurance manager for a treaty. An open question is answered by its owner, such as the compliance officer for a filing or the pricing actuary for a rate, or by the proposer where the proposal leaves something out. Each dependent item is changed by its owner.
