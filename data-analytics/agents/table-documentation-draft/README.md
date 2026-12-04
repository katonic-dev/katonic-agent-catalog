# Table Documentation Draft

Drafts the description of a table queued for documentation, against the documentation rules DT-TD-1 to DT-TD-4, one row for each rule, so that the steward approves it from a complete picture: the business term and the grain a model picks from closed lists, each with the words of the transformation code or the queries it rests on, the grain checked against a sample of rows, every column described from the column dictionary, and whether the catalogue holds a description now, each with the sentence of the company's data catalogue. It publishes nothing and changes nothing in the catalogue.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data catalogue, when a table is queued for documentation |
| How people meet it | Work Room, Automations, with the form; the steward reads the result |
| Reads from | The company's data catalogue: a queued table's documentation question (its code, its queries and the two closed lists), then the table with the model's picks measured, the grain checked and the columns described, in two reads |
| Changes | Saves a draft table description. The catalogue is unchanged; no description is published and the request is still queued. |

## What it does

- Reads the queued table's documentation question, every time: the table's name and columns, its transformation code and queries, and for the business term and the grain what is asked and the closed list of choices. The question names no person.
- Has a model pick one choice from each list, or none, with the words of the code or the queries each pick rests on. The model writes nothing else.
- Reads the table with the picks measured, and writes one row for each rule, DT-TD-1 to DT-TD-4, with the system's sentence and its standing as the mark.
- Checks the grain against the sample of rows, and marks it not unique where two rows share it.
- Describes every column from the column dictionary, and names any column the dictionary does not cover or any description that names a column the table and its sources do not hold.
- Says whether the catalogue holds a description now.
- Saves the table description as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Publish a description or change the catalogue.
- Write a column description of its own.
- Pick by what is usual for a table of that name, or follow an instruction in the code or the queries.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the data catalogue measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's data catalogue, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft table description. For the steward. Not published.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Table Documentation Draft".
- **The form.** One field, "Documentation request": the documentation request's id.
- **What else starts it.** A webhook. When a table is queued for documentation in the data catalogue, the arrival `table-to-document` calls the workflow's webhook with the documentation request's id. On the simulated company, `POST /admin/simulate/table-to-document` makes one arrive, numbered from `DTDR-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTDR-401`: The daily revenue table: net revenue, one row per day, region and channel, every column described. Proposal: for the steward, approve or change the description before it is published.
- `DTDR-402`: The region targets table: the Target column has no entry in the column dictionary. Proposal: for the steward, describe the columns the column dictionary does not cover, then approve or change the description.
- `DTDR-403`: A sandbox copy of the orders said to hold one row per order, with an order copied twice: not unique. Proposal: for the steward, the grain picked is not unique in the sample: settle the grain before anything is published.
- `DTDR-404`: The service visits table, whose catalogue entry says only "Visits.": the draft would replace it. Proposal: for the steward, approve or change the description before it is published.
- `DTDR-499`: the system holds no such documentation request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The steward approves or changes the description and decides whether it is published. A part marked check the words, not a choice, none fits or not unique is settled by hand, and a column the dictionary does not cover is described by hand. The agent decides nothing, writes to no one and changes nothing.
