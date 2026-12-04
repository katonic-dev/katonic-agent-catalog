# Ethics Investigation Chronology

Reads an ethics case and prepares the chronology, so that the ethics investigator plans the next step from a complete picture: a document index, and one row for each allegation with its dated chronology from the case log and the documents linked to it, or that it has no document yet, each with the sentence of the company's compliance system. People are named only by role or code. It reaches no finding about anyone.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when an ethics case is brought up for a chronology |
| How people meet it | Work Room, Automations, with the form; the ethics investigator reads the result |
| Reads from | The company's compliance system: the ethics case as held, with its allegations, the investigator's case log and the document register, in one read |
| Changes | Saves a draft investigation chronology. The case log and the document register are unchanged; no finding is reached. |

## What it does

- Reads the case, every time. One read gives the case as held and what the system worked out: the document index and one standing and one sentence for each allegation.
- Writes one row for each allegation, with the system's sentence and its standing as the mark: no document yet, undated entry or documented.
- Gives each allegation's log entries in date order, with any undated entry last.
- Gives the documents linked to each allegation, and the document index of the case.
- Names the documents linked to no allegation.
- Saves the investigation chronology as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Reach a finding or say whether an allegation is true.
- Identify a person the case names by role or code.
- Contact anyone in the case.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the compliance system's fields and sentences.
- The company's compliance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft investigation chronology. For the ethics investigator. No finding reached.", a five-column table (#, Allegation, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Ethics Investigation Chronology".
- **The form.** One field, "Ethics case": the ethics case's id.
- **What else starts it.** A webhook. When an ethics case is brought up for a chronology, the arrival `ethics-case` calls the workflow's webhook with the ethics case's id. On the simulated company, `POST /admin/simulate/ethics-case` makes one arrive, numbered from `RXEC-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXEC-9201`: An overtime case with the claims, the rota and the approval log gathered: a full chronology. Proposal: for the ethics investigator, every allegation has a linked document: read the chronology and the index.
- `RXEC-9202`: Split invoices are documented, but the undeclared gift has only a log entry so far. Proposal: for the ethics investigator, an allegation has no linked document yet: decide what is gathered.
- `RXEC-9203`: A van-use case where the request for tracking data was logged with no date. Proposal: for the ethics investigator, date the log entries that have no date before the chronology is used.
- `RXEC-9204`: A tender scoring case where the panel minutes are in the register but linked to nothing. Proposal: for the ethics investigator, every allegation has a linked document: read the chronology and the index.
- `RXEC-9205`: A bullying report with a witness noted but no date and no document yet. Proposal: for the ethics investigator, an allegation has no linked document yet: decide what is gathered.
- `RXEC-9199`: the system holds no such ethics case. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The ethics investigator decides what is gathered next, who is interviewed and what the case concludes. The agent decides nothing, writes to no one and changes nothing.
