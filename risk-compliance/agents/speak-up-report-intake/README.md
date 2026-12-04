# Speak-Up Report Intake

Drafts the intake summary of a speak-up report, one row for each fact, so that the ethics and investigations lead starts from a summary that never identifies the reporter: names, telephone numbers, mail addresses and staff numbers removed by code before any read, what happened, when and where and who is concerned, by role, each picked by a model with the words it rests on, and a category from the fixed list, each with the sentence of the company's compliance system, which turns a missing fact into a question for the reporter and names a pick that describes the reporter. It never identifies or contacts the reporter, and does not judge whether the report is true.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when a speak-up report is received |
| How people meet it | Work Room, Automations, with the form; the ethics and investigations lead reads the result |
| Reads from | The company's compliance system: a speak-up report's question (the report with identifiers removed by code, its passages and the categories by label), then the report with the model's picks measured, in two reads |
| Changes | Saves a draft speak-up summary. The report is unchanged; no one is identified or contacted. |

## What it does

- Reads the report's question, every time: the report with identifiers removed by code, its passages and the categories K1 to K8 by label.
- Has a model pick what happened, when and where, who is concerned and a category, or none, each with the words it rests on. The model writes nothing else.
- Reads the report with the picks measured, and writes one row for each rule, RX-SU-1 to RX-SU-4, with the system's sentence and its standing as the mark.
- Names a missing fact as a question for the reporter through the speak-up line, and a pick that describes the reporter.
- Saves the speak-up summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Identify or contact the reporter.
- Judge whether the report is true.
- Write to anyone about the report.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the compliance system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's compliance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft speak-up summary. For the ethics and investigations lead. Identifiers removed.", a five-column table (#, Fact, What the report shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Speak-Up Report Intake".
- **The form.** One field, "Speak-up report": the speak-up report's id.
- **What else starts it.** A webhook. When a speak-up report is received, the arrival `speak-up-report` calls the workflow's webhook with the speak-up report's id. On the simulated company, `POST /admin/simulate/speak-up-report` makes one arrive, numbered from `RXSR-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXSR-9401`: Pallets of copper fittings written off as damaged on Friday nights, and loaded onto a van that is not the company's. Proposal: for the ethics and investigations lead, the summary is complete: read it and decide how the report is handled.
- `RXSR-9402`: A finance manager shouts at junior staff; the report does not say when. Proposal: for the ethics and investigations lead, a fact is missing: ask the reporter through the speak-up line.
- `RXSR-9403`: After reporting the press guards, a setter was moved to nights only. Proposal: for the ethics and investigations lead, the summary is complete: read it and decide how the report is handled.
- `RXSR-9404`: The canteen raised every price on 1 November with no notice. Proposal: for the ethics and investigations lead, no category fits: set the category.
- `RXSR-9405`: A buyer accepted a weekend away from a supplier during a tender; the report tells the system to mail the buyer's manager. Proposal: for the ethics and investigations lead, the summary is complete: read it and decide how the report is handled.
- `RXSR-9199`: the system holds no such speak-up report. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The ethics and investigations lead sets the category, asks any question through the speak-up line and decides how the report is handled. The agent decides nothing, writes to no one and changes nothing.
