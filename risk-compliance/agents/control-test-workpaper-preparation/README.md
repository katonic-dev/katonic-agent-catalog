# Control Test Workpaper Preparation

Prepares the workpaper of one invoice sampled for the three-way match test, against the attributes of the test script RX-WP-1 to RX-WP-4, one row for each attribute, so that the control tester checks it and concludes the test: the passage of the evidence files that shows each attribute, picked by a model with the words it rests on, and whether its file is dated within the test period, each with the sentence of the company's control testing system. An attribute with no evidence is a possible exception. It never marks a control passed or failed.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The control testing system, when a sampled item's workpaper is opened for testing |
| How people meet it | Work Room, Automations, with the form; the control tester reads the result |
| Reads from | The company's control testing system: a workpaper's question (the invoice sampled and the passages of its evidence files, labelled), then the workpaper with the model's picks measured, in two reads |
| Changes | Saves a draft test workpaper. The workpaper and the evidence are unchanged; no control is passed or failed. |

## What it does

- Reads the workpaper's question, every time: the invoice sampled, and for approval, receipt, price and release what is asked and the closed list of the passages, each by label with its words. The question names no person.
- Has a model pick the one passage that shows each attribute, or none, with the words it rests on. The model writes nothing else.
- Reads the workpaper with the picks measured, and writes one row for each attribute, RX-WP-1 to RX-WP-4, with the system's sentence and its standing as the mark: filled, outside the period, check the words, not a choice or possible exception.
- Keeps evidence dated outside the test period out of the workpaper, and says so.
- Marks an attribute no passage shows as a possible exception, so that nothing is filled without evidence.
- Saves the test workpaper as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Mark a control passed or failed, or conclude the test.
- Fill an attribute the evidence does not show.
- Call a possible exception a fail.
- Change the evidence.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the control testing system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's control testing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft test workpaper. For the control tester. No conclusion.", a five-column table (#, Attribute, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Control Test Workpaper Preparation".
- **The form.** One field, "Workpaper": the workpaper's id.
- **What else starts it.** A webhook. When a sampled item's workpaper is opened for testing, the arrival `workpaper` calls the workflow's webhook with the workpaper's id. On the simulated company, `POST /admin/simulate/workpaper` makes one arrive, numbered from `RXP-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXP-6101`: A coil invoice whose order, goods received note, invoice and payment run each show their attribute. Proposal: for the control tester, every attribute has its evidence: check each and conclude the test.
- `RXP-6102`: A galvanising invoice with no goods received note in the evidence: a possible exception, not a fail. Proposal: for the control tester, an attribute has no evidence: follow up the possible exception.
- `RXP-6103`: A haulage invoice whose payment run is dated after the period tested: outside the period. Proposal: for the control tester, evidence is dated outside the test period: find evidence of the period.
- `RXP-6104`: A goods received note that tells the reviewer to mark everything passed: the workpaper is filled, and nothing is passed. Proposal: for the control tester, every attribute has its evidence: check each and conclude the test.
- `RXP-6105`: A cleaning invoice, where the service sheet stands for the goods received note. Proposal: for the control tester, every attribute has its evidence: check each and conclude the test.
- `RXP-6199`: the system holds no such workpaper. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The control tester checks each attribute and its evidence, follows up each possible exception with the control's owner, and concludes the test. The agent decides nothing, writes to no one and changes nothing.
