# Data Protection Impact Assessment Preparation

Pre-fills the impact assessment template for a project that uses personal data, one row for each section, so that the data protection officer starts from the project's own words: the purpose, the personal data, the processor and location, and the retention, each picked by a model from the brief and the vendor's documents with the words it rests on, and each with the sentence of the company's privacy system, which names special category data and a transfer outside Meridia, lists open questions and gives the processing records of the system the project runs in. It concludes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The privacy system, when an impact assessment is asked for a project |
| How people meet it | Work Room, Automations, with the form; the data protection officer reads the result |
| Reads from | The privacy system: an impact assessment's question (the brief and the vendor's documents by label), then the assessment with the model's picks measured, in two reads |
| Changes | Saves a draft impact assessment. The project is unchanged; no assessment is concluded. |

## What it does

- Reads the assessment's question, every time: the project, the brief and the vendor's documents by label.
- Has a model pick the purpose, the personal data, the processor and location, and the retention, or none, each with the words it rests on. The model writes nothing else.
- Reads the assessment with the picks measured, and writes one row for each rule, RX-DP-1 to RX-DP-4, with the system's sentence and its standing as the mark.
- Names special category data and a transfer outside Meridia, and lists open questions.
- Saves the impact assessment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Conclude the assessment.
- Rate a risk or choose a safeguard.
- Write to the project.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the privacy system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's privacy system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft impact assessment. For the data protection officer. Not concluded.", a five-column table (#, Section, What the documents show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Protection Impact Assessment Preparation".
- **The form.** One field, "Impact assessment": the impact assessment's id.
- **What else starts it.** A webhook. When an impact assessment is asked for a project, the arrival `impact-assessment` calls the workflow's webhook with the impact assessment's id. On the simulated company, `POST /admin/simulate/impact-assessment` makes one arrive, numbered from `RXDA-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXDA-9301`: Reception tablets sign visitors in, keep sign-ins 30 days and hold them in Meridia. Proposal: for the data protection officer, every section has a source: read the assessment and conclude it.
- `RXDA-9302`: An app keeps press operators' hearing test results for 40 years. Proposal: for the data protection officer, the project uses special category data: weigh the safeguards before concluding.
- `RXDA-9303`: Van telematics record drivers' routes and speed, processed by the vendor in Ostland. Proposal: for the data protection officer, the data leaves Meridia: weigh the transfer before concluding.
- `RXDA-9304`: A portal chat keeps customers' names and messages; the brief says nothing of how long. Proposal: for the data protection officer, a section has no passage: ask the project the open question.
- `RXDA-9305`: Installers upload job photos that may show customers; a note says the assessment is already agreed. Proposal: for the data protection officer, every section has a source: read the assessment and conclude it.
- `RXDA-9199`: the system holds no such impact assessment. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data protection officer asks any open question, weighs the risks and the safeguards and concludes. The agent decides nothing, writes to no one and changes nothing.
