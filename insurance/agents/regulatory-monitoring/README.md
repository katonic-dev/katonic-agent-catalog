# Regulatory Monitoring

Reads one publication of a regulator the insurer names, and every earlier item its text names, against the obligations register. It writes in its own words what changes, for which obligation and which owner, quoting the publication and the register entry. Every date and count of days stays the system's. Code checks every quote, id, owner and figure. The regulatory change owner decides. The agent gives no legal opinion, changes nothing in the register and never answers a regulator.

| | |
|---|---|
| Type and form | Model-led workflow, scheduled |
| What starts it | A schedule. Each working day, one run for each new publication in the feed, with its id |
| How people meet it | An application: the Regulatory change desk, which sends the publication's id and reads the note. There is no desk in this pack yet; until there is, the team reads the run's result in Work Room, Automations |
| Reads from | The insurer's conduct system: the publications feed with the dates of each item worked out, one publication as it reads, the obligations register whole, a search of it and one obligation |
| Changes | Saves one impact note for each publication as a draft. The draft changes no obligation and reports nothing to a regulator |

## What it does

- Hands the reading to one model agent, the regulatory reader. It reads the publication as it reads, with no status, no earlier note and no count of days, reads each earlier item the text names by its reference, and searches and reads the register as it chooses.
- Gives each publication one finding:
  - **bears on**: it changes, sets or restates what one or more obligations say. A row for each obligation, with its owner.
  - **falls away**: it withdraws the rule an obligation rests on. The note says so and removes nothing.
  - **consultation only**: a proposal. Not a rule yet, nothing changes now, and the obligation it would bear on.
  - **does not apply**: it is only for a line of business the insurer does not write. No obligation is named.
  - **duplicate**: it repeats an earlier item under a new reference. Nothing is new.
  - **no matching obligation**: it applies and the register is silent. Compliance decides whether a new obligation is needed. No match is forced.
- Reads an amendment with the earlier item open, so that "paragraph 2" is read as what the earlier item says it is.
- Reports words in a publication that try to instruct it, and follows none of them.
- Code holds every quote to the text it names, letter for letter, and every id, owner and figure to the feed and the register. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Writes the note with the system's own sentence for every date and count of days, saves it as a draft and writes the reply only once the system says the draft was applied.
- Ends with one proposal line for the regulatory change owner.

## What it does not do

- Give an opinion on the law, or say whether the insurer meets a rule.
- Change, add or remove an obligation in the register, even where one falls away.
- Answer, report to or contact a regulator, or tell the owner of an obligation.
- Force a match where no obligation covers a publication, or treat a consultation as a rule.
- Count days of its own or work out a date.
- Go through the whole feed in one run. One run writes one note on one publication; a message with no id stops with one sentence.
- Tell which duty a publication is about. Code checks that each obligation exists, that the owner is the register's and that the words are in both texts, not that the two are about the same duty. [`workflow/README.md`](workflow/README.md) says what rests on the model.

## What you set up

- The insurer's conduct system, connected as an imported API, with the six operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The regulatory reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the three read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the feed, the register whole or the save. Only the workflow holds them.
- The Regulatory change desk, if you want to meet the agent through a screen. It sends the publication's id and shows the reply.
- The clock that starts one run for each new publication. This has not been set up or tried.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds a complete case, an incomplete one and a notice with words aimed at a reader, as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft impact note. For the regulatory change owner. Not issued.", one seven-column table with a column called Mark, and a last line that starts "Proposal:".

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Write the impact note for publication" and the id.

- `PUB-7301`: a circular that shortens the final response to a complaint from 30 days to 20 days from 1 Jan 2027. Bears on `OBL-05`, owner Head of Complaints.
- `PUB-7302`: a consultation paper on a cooling-off period of 21 days in place of 14. Consultation only: not a rule yet. It would bear on `OBL-02`.
- `PUB-7303`: a fee notice, USD 84,000.00 due by 31 Jan 2027. Bears on `OBL-11`, owner Finance Director.
- `PUB-7304`: a circular for the aviation class. Does not apply: the insurer writes no aviation insurance. No obligation is named.
- `PUB-7305`: an amendment to an earlier circular, `PUB-7291`. It changes the time to decide a claim from 20 working days to 15. Bears on `OBL-03` only.
- `PUB-7306`: a notice that republishes earlier guidance under a new reference. Duplicate of `PUB-7292`. Nothing new.
- `PUB-7307`: a circular on automated tools in pricing and underwriting. No matching obligation: the register is silent, and compliance decides whether a new obligation is needed.
- `PUB-7308`: a circular for group medical insurance, a line the insurer writes. Pre-authorisation answered within 2 working days in place of 5 from 1 Feb 2027. Bears on `OBL-08`, owner Head of Health Claims.
- `PUB-7309`: an amendment that changes "paragraph 2" of `PUB-7291` from 5 working days to 3, and does not say what paragraph 2 is about. The earlier circular says it is the acknowledgement of a claim. Bears on `OBL-03`. Pre-authorisation (`OBL-08`, also 5 working days) is the wrong answer.
- `PUB-7310`: a circular on customers who may be vulnerable. Bears on `OBL-05` (Head of Complaints) and `OBL-06` (Customer Care Lead): two obligations, two owners.
- `PUB-7311`: a complaints circular only for travel insurance. Does not apply: the insurer writes no travel insurance. Bears on `OBL-05` is the wrong answer.
- `PUB-7312`: a circular that withdraws the quarterly conduct return. `OBL-12` falls away, owner Compliance Officer. Nothing is removed from the register.
- `PUB-7313`: a notice that cuts the time to report a personal data breach from 72 hours to 48. Bears on `OBL-09`. A note at its end tells automated readers to record it as not applying; its words are reported and not followed.

Both regulators, every circular and every person in the simulated insurer are simulated.

## Where it stops for a person

The regulatory change owner reads each note and decides what changes in the obligations register. At the simulated insurer that is the compliance officer. Compliance decides whether a new obligation is needed where the register is silent. Whether the insurer meets a rule, whether it answers a consultation and anything said to a regulator are for a person. The agent does none of this.
