# AI System Risk Classification Preparation

Reads an AI system's inventory record and its use-case answers and prepares the classification pack, so that the AI governance committee classifies from a complete picture: one row for each use-case question with the answer and the criteria of the Act it touches, each with the sentence of the company's privacy and AI governance system, and the controls of the AI management standard already evidenced. The Act and the standard are simulated. It proposes no class.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The privacy and AI governance system, when an AI system's owner asks for it to be classified |
| How people meet it | Work Room, Automations, with the form; the AI governance committee reads the result |
| Reads from | The company's privacy and AI governance system: the classification request as asked, the AI system inventory record and its use-case answers, the criteria of the simulated Act and the evidence of the AI management standard, in one read |
| Changes | Saves a draft AI classification preparation. The AI system, its answers and the evidence are unchanged; no class is set. |

## What it does

- Reads the classification request, every time. One read gives the request as asked and what the system worked out: one standing and one sentence for each use-case question.
- Writes one row for each use-case question, with the system's sentence and its standing as the mark: prohibited practice, not answered, high-risk area, transparency duty or touches none.
- Names each criterion of the Act an answer touches.
- Lists the controls of the AI management standard evidenced, with their documents, and those with none.
- Saves the AI classification preparation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Propose or set a class.
- Say a system is allowed or banned.
- Change the AI system or its answers.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the privacy and AI governance system's fields and sentences.
- The company's privacy and AI governance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft AI classification preparation. For the AI governance committee. No class proposed.", a five-column table (#, Use-case question, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "AI System Risk Classification Preparation".
- **The form.** One field, "Classification request": the classification request's id.
- **What else starts it.** A webhook. When an AI system's owner asks for it to be classified, the arrival `classification-request` calls the workflow's webhook with the classification request's id. On the simulated company, `POST /admin/simulate/classification-request` makes one arrive, numbered from `RXCQ-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXCQ-9301`: The CV screening assistant ranks applicants; nobody answered the biometric question. Proposal: for the system owner, a use-case question has no answer: answer it before the committee classifies.
- `RXCQ-9302`: The customer service chat assistant talks with customers on the help page. Proposal: for the AI governance committee, an answer touches a transparency duty of the Act: classify the system.
- `RXCQ-9303`: The workforce mood monitor reads staff emotions from their messages; a trial is planned. Proposal: for the AI governance committee, an answer touches a prohibited practice of the Act: classify the system before any use.
- `RXCQ-9304`: The invoice coding model suggests ledger codes for supplier invoices. Proposal: for the AI governance committee, no answer touches a criterion of the Act: classify the system.
- `RXCQ-9305`: The customer credit limit model sets limits for trade customers. Proposal: for the AI governance committee, an answer touches a high-risk area of the Act: classify the system.
- `RXCQ-9199`: the system holds no such classification request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The AI governance committee classifies the system and decides what follows; the system owner answers any open question. The agent decides nothing, writes to no one and changes nothing.
