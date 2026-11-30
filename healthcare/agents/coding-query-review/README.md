# Coding Query Review

For a coding query a coder has raised with a clinician, sets out what the coding manager needs to close or chase it, as the organisation's revenue system measured each item against the coding rules CO-1 to CO-6: the coder's question, each document on the encounter with its state (preliminary, final or amended), version and authenticator, the codes already on the encounter with the documentation the code table requires for each, and whether the query is still open, overdue, answered by the clinician or overtaken by an amended document. It never suggests a code, never assigns one and never replaces a clinician's answer.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the coding system when a coder raises a query, or a person starting it by hand |
| How people meet it | A coding query: the Revenue cycle desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's revenue system: the query with its text and answers, the encounter's documents and codes with each code's table entry, the status, the answer of record, the working days since the query was raised and the system's measure of each item, in one read |
| Changes | Saves a draft review. The draft assigns no code, replaces no answer and leaves the query and the encounter's codes as they were |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the query, every time. One read gives the query as raised (the coder's text, the date, the document and version it was raised on, and each answer with its origin) and what the system worked out: the encounter's documents and codes with each code's table entry, the status, the answer of record, whether the document was amended after the query, the working days since it was raised for an open query, and a standing and a sentence for each item.
- Writes the coder's question first, then one row for each item, in the system's order, with the system's sentence and its standing as the mark: open, overdue, not overdue, answered, overtaken, final, preliminary, amended, recorded, disagree or rules silent. It judges no item again and works out no date or count of working days.
- Marks a query open on its 7th working day as not overdue, and a query raised on the amended version itself as not overtaken, with the system's sentence that says so.
- Keeps the clinician's answer as the answer of record. An entry filled automatically by the coding system is recorded with its origin and does not replace it.
- Where the answer of record and a final document disagree, shows both and chooses neither.
- Where the code table gives no documentation requirement for a code, marks it rules silent.
- Names only codes already on the encounter or in the coder's query.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the query is still open; answered by the clinician; overtaken by an amended document; the records disagree; or the rules are silent.

## What it does not do

- Suggest a code, say which code fits, or assign one.
- Close or chase a query, or replace or change a clinician's answer.
- Give clinical advice, or say whether a patient had a condition.
- Work out a date or a count of working days, or read an item by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the coding manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's revenue system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the encounter's documents and codes with each code's table entry, so the agent reads neither the code table nor the coding rules apart.
- The Revenue cycle desk, which sends the query's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_coding_query_review` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Coding Query Review".
- **The form.** One field, "Coding query": the query's id.
- **What a run does.** It is given the message "Review coding query" with that id, the same message the tests send. A Tool step reads the case, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word.
- **What else starts it.** A call from the coding system when a coder raises a query, with the query's id. On the invented organisation, `POST /admin/simulate/coding-query-raised` makes that call for the demo, adding a query from `CQ-8470`, raised on the organisation date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the organisation holds after each, and one start by the call.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `CQ-8401`: open on its 7th working day, so not overdue, and raised on the amended version itself, so not overtaken. Proposal: the query is still open.
- `CQ-8402`: answered by the clinician on 24 Nov 2026. An entry filled automatically from the laboratory feed on 27 Nov 2026 is recorded and does not replace the answer. Proposal: answered by the clinician.
- `CQ-8403`: raised on a preliminary version that was amended after the query was raised: overtaken. Proposal: overtaken by an amended document.
- `CQ-8404`: the clinician's answer says ruled out; a final discharge summary lists the condition: disagree. Proposal: the records disagree.
- `CQ-8405`: the code table gives no documentation requirement for frailty: rules silent. Proposal: the rules are silent.
- `CQ-8411`: open for 10 working days, with Charter Day not counted: overdue. Proposal: the query is still open.
- `CQ-8499`: the system holds no such query. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The coding manager closes or chases the query and settles a disagreement between the clinician's answer and a final document with the clinicians; the coder assigns the code from the clinician's documentation. The agent decides nothing, suggests no code, gives no clinical advice and changes nothing.
