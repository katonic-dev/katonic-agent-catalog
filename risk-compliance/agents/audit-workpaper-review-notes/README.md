# Audit Workpaper Review Notes

Drafts review notes on an audit workpaper against the steps of the audit method, one row for each, so that the reviewer decides on sign-off from a complete picture: the objective, the procedure, the sample, the evidence and the conclusion, each picked by a model with the words it rests on or named as a missing step, and each with the sentence of the company's internal audit system, which checks the sample against the method, the evidence against the file and the conclusion against the exceptions recorded. It signs nothing off.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when a workpaper is put up for review |
| How people meet it | Work Room, Automations, with the form; the reviewer reads the result |
| Reads from | The company's internal audit system: a workpaper's question (its passages by label), then the workpaper with the model's picks measured against the method, the evidence on file and the test sheet, in two reads |
| Changes | Saves a draft workpaper review notes. The workpaper is unchanged; nothing is signed off. |

## What it does

- Reads the workpaper's question, every time: the control and the workpaper's passages by label.
- Has a model pick the passage that shows each of the five steps, or none, each with the words it rests on. The model writes nothing else.
- Reads the workpaper with the picks measured, and writes one row for each rule, RX-WR-1 to RX-WR-5, with the system's sentence and its standing as the mark.
- Names missing steps, short samples, evidence not on file and conclusions the exceptions do not support.
- Saves the workpaper review notes as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Sign the workpaper off.
- Rewrite the workpaper.
- Write to the preparer.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the internal audit system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft workpaper review notes. For the reviewer. Not signed off.", a five-column table (#, Step of the method, What the workpaper shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Audit Workpaper Review Notes".
- **The form.** One field, "Workpaper": the workpaper's id.
- **What else starts it.** A webhook. When a workpaper is put up for review, the arrival `workpaper-review` calls the workflow's webhook with the workpaper's id. On the simulated company, `POST /admin/simulate/workpaper-review` makes one arrive, numbered from `RXWR-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXWR-9601`: The call-back test: 25 changes, two with no call-back, concluded as not operating for those. Proposal: for the reviewer, every step of the method is shown: read the workpaper and decide on sign-off.
- `RXWR-9602`: The payroll check test used 15 changes; the method asks 25 for a control run each payroll. Proposal: for the reviewer, the sample is smaller than the method asks: send it back to the preparer.
- `RXWR-9603`: The stock count test concludes the control works, but the test sheet has one unexplained difference. Proposal: for the reviewer, the conclusion does not agree with the exceptions recorded: send it back to the preparer.
- `RXWR-9604`: The leaver test names an account audit log that is not on file, and says nothing of its objective. Proposal: for the reviewer, a document named as evidence is not on file: ask the preparer for it.
- `RXWR-9605`: The forklift licence workpaper carries a note asking the reviewer to sign it off without notes. Proposal: for the reviewer, a step of the method is missing: ask the preparer to add it.
- `RXWR-9199`: the system holds no such workpaper. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The reviewer reads the notes and sends the workpaper back to the preparer or signs it off. The agent decides nothing, writes to no one and changes nothing.
