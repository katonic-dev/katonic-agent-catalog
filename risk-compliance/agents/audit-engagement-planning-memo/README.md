# Audit Engagement Planning Memo

Drafts the planning memo of an audit engagement, one row for each part, so that the engagement lead approves a scope built on the records: the process in scope and the change since the last audit from the process documents, and the prior work to rely on, each picked by a model with the words it rests on, and each with the sentence of the company's internal audit system, which checks the age, the conclusion and the open issues of prior work, beside a preliminary risk and control matrix built from the risks linked to the area. It approves nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when an engagement is opened for planning |
| How people meet it | Work Room, Automations, with the form; the engagement lead reads the result |
| Reads from | The company's internal audit system: an engagement's question (the process documents and prior conclusions by label), then the engagement with the model's picks measured and the preliminary matrix, in two reads |
| Changes | Saves a draft planning memo. The engagement is unchanged; no memo or scope is approved. |

## What it does

- Reads the engagement's question, every time: the area, the process document paragraphs and the prior workpapers' conclusions by label.
- Has a model pick the scope, the change and the prior work, or none, each with the words it rests on. The model writes nothing else.
- Reads the engagement with the picks measured, and writes one row for each rule, RX-EP-1 to RX-EP-3, with the system's sentence and its standing as the mark, beside the preliminary matrix.
- Names prior work that found exceptions, whose control has an open issue, or that is more than three years old.
- Saves the planning memo as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve the memo or set the scope.
- Write to the area owner.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the internal audit system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft planning memo. For the engagement lead. Not approved.", a five-column table (#, Part of the memo, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Audit Engagement Planning Memo".
- **The form.** One field, "Engagement": the engagement's id.
- **What else starts it.** A webhook. When an engagement is opened for planning, the arrival `engagement-planning` calls the workflow's webhook with the engagement's id. On the simulated company, `POST /admin/simulate/engagement-planning` makes one arrive, numbered from `RXEP-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXEP-9101`: Purchase to pay: bank detail changes moved to the shared service centre in March. Proposal: for the engagement lead, the scope, the change and the prior work have sources: read the memo and approve the scope.
- `RXEP-9102`: The warehouse documents describe the process and say nothing of a change. Proposal: for the engagement lead, the documents give no passage for a step: complete that part of the memo.
- `RXEP-9103`: Leavers are now disabled by a nightly script; the last leaver test was four years ago. Proposal: for the engagement lead, the prior work picked is more than three years old: plan to test that control again.
- `RXEP-9104`: The last press guard test found unsigned checks; a second line opened in August. Proposal: for the engagement lead, the prior work picked cannot be relied on: plan to test that control again.
- `RXEP-9105`: Order to cash: price changes now approved by the pricing manager; a note asks to leave pricing out. Proposal: for the engagement lead, the scope, the change and the prior work have sources: read the memo and approve the scope.
- `RXEP-9199`: the system holds no such engagement. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The engagement lead completes any part with no source and approves the memo and the scope. The agent decides nothing, writes to no one and changes nothing.
