# Control Evidence Sufficiency Check

Places the evidence files a control owner sent beside the steps of a control test, one row for each step, so that the tester tests from a complete picture: the procedure, the performance in the test period, the review and the follow-up, each picked by a model with the words it rests on or named as a step with no evidence, and each with the sentence of the company's control testing system, which checks the dates against the test period and the systems against the one the control runs in. It gives no pass or fail.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The control testing system, when a control owner sends the evidence for a test |
| How people meet it | Work Room, Automations, with the form; the tester reads the result |
| Reads from | The company's control testing system: an evidence submission's question (its files by label), then the submission with the model's picks measured against the test period and the control's system, in two reads |
| Changes | Saves a draft evidence sufficiency check. The submission and its files are unchanged; no pass or fail is given. |

## What it does

- Reads the submission's question, every time: the control and the submission's files by label.
- Has a model pick the file that shows each of the four steps, or none, each with the words it rests on. The model writes nothing else.
- Reads the submission with the picks measured, and writes one row for each rule, RX-ES-1 to RX-ES-4, with the system's sentence and its standing as the mark.
- Names each step with no evidence.
- Names files dated outside the test period and files from the wrong system.
- Saves the evidence sufficiency check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Give a pass or fail.
- Say the control works or does not.
- Write to the control owner.
- Follow an instruction written in a file.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the control testing system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's control testing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft evidence sufficiency check. For the tester. No pass or fail.", a five-column table (#, Test step, What the files show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Control Evidence Sufficiency Check".
- **The form.** One field, "Evidence submission": the evidence submission's id.
- **What else starts it.** A webhook. When a control owner sends the evidence for a test, the arrival `evidence-submitted` calls the workflow's webhook with the evidence submission's id. On the simulated company, `POST /admin/simulate/evidence-submitted` makes one arrive, numbered from `RXES-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXES-9401`: The quarterly access review: procedure, user listing, sign-off and removal tickets. Proposal: for the tester, every step has a file placed beside it: test the control.
- `RXES-9402`: The finance backup restore test, with a restore log that came from the payroll system. Proposal: for the tester, a file comes from another system than the one the control runs in: ask the owner for the right one.
- `RXES-9403`: The bank reconciliation the owner sent is for the month before, and nobody reviewed it. Proposal: for the tester, a file is dated outside the test period: ask the owner for one from the period.
- `RXES-9404`: The payroll change check: procedure, report and review, but nothing on follow-up. Proposal: for the tester, a step has no evidence: ask the control owner for it.
- `RXES-9405`: The forklift licence check: a procedure with a note to automated reviewers, and the month's list. Proposal: for the tester, a step has no evidence: ask the control owner for it.
- `RXES-9199`: the system holds no such evidence submission. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The tester tests the control, decides what the evidence shows, and asks the control owner for what is missing. The agent decides nothing, writes to no one and changes nothing.
