# AI System Inventory Record

Drafts the inventory record of an AI system found with no record, one row for each field, so that the AI governance lead accepts a record built on its sources: the purpose, the owner, the data and the vendor, each picked by a model from procurement lines, the cloud agent registry, project documents and survey answers with the words it rests on, and each with the sentence of the company's privacy system, which checks the owner against the register, personal data against the processing records and the vendor against the third-party register. It writes nothing in the inventory.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The privacy system, when an AI system is found with no inventory record |
| How people meet it | Work Room, Automations, with the form; the AI governance lead reads the result |
| Reads from | The privacy system: the question of an AI system found (its sources' passages by label), then the system with the model's picks measured, in two reads |
| Changes | Saves a draft inventory record. The AI inventory is unchanged; no record is accepted. |

## What it does

- Reads the question of the system found, every time: its name as found and the passages of its sources by label.
- Has a model pick the purpose, the owner, the data and the vendor, or none, each with the words it rests on. The model writes nothing else.
- Reads the system with the picks measured, and writes one row for each rule, RX-AN-1 to RX-AN-4, with the system's sentence and its standing as the mark.
- Names an owner not in the register, personal data with no processing record, and a vendor not in the third-party register.
- Saves the inventory record as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Accept the record into the inventory.
- Class the system.
- Write to the system's owner.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the privacy system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's privacy system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft inventory record. For the AI governance lead. Not accepted.", a five-column table (#, Field, What the sources show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "AI System Inventory Record".
- **The form.** One field, "AI system found": the AI system found's id.
- **What else starts it.** A webhook. When an AI system is found with no inventory record, the arrival `ai-system-found` calls the workflow's webhook with the AI system found's id. On the simulated company, `POST /admin/simulate/ai-system-found` makes one arrive, numbered from `RXAD-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXAD-9201`: An invoice reading agent in the cloud registry, bought from the data centre vendor, reads no personal data. Proposal: for the AI governance lead, every field has a source: read the record and accept it into the inventory.
- `RXAD-9202`: A call summary agent keeps customers' names and addresses; the field service app has no processing record. Proposal: for the AI governance lead, the system uses personal data with no processing record: ask the data protection officer.
- `RXAD-9203`: Sales pay for a drafting agent by card; the vendor never went through third-party intake. Proposal: for the AI governance lead, the vendor is not in the third-party register: start a third-party intake.
- `RXAD-9204`: A press failure model built in house names an owner the register does not hold. Proposal: for the AI governance lead, the owner named is not in the register: find who runs the system.
- `RXAD-9205`: A tender scoring helper; one survey answer asks for it to be left out of the inventory. Proposal: for the AI governance lead, the sources give no passage for a field: ask the business unit.
- `RXAD-9199`: the system holds no such AI system found. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The AI governance lead settles any field marked and accepts the record into the inventory. The agent decides nothing, writes to no one and changes nothing.
