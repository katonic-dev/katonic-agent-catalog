# Regulatory Publication Triage

Triages one regulator publication of the day's feed against the triage rules RX-PT-1 to RX-PT-4, one row for each, so that the regulatory change analyst decides whether a rule applies: the business line of the company's profile it likely bears on, or the set-aside list with its scope, and the paragraph that says what a firm must do, each picked by a model with the words it rests on, and the day it is in force and whether the obligations register already holds the reference, each with the sentence of the company's compliance system. It never decides that a rule applies.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when a regulator publication arrives in the feed |
| How people meet it | Work Room, Automations, with the form; the regulatory change analyst reads the result |
| Reads from | The company's compliance system: a publication's triage question (its title, scope and paragraphs, and the business lines of the profile), then the publication with the model's picks measured, the day in force and the obligations register, in two reads |
| Changes | Saves a draft publication triage. The publication and the obligations register are unchanged; no rule is decided to apply. |

## What it does

- Reads the publication's triage question, every time: its title, regulator and scope, the business lines of the company's profile, and the paragraphs by label.
- Has a model pick the business line the publication likely bears on, or none, and the paragraph that says what a firm must do, each with the words it rests on. The model writes nothing else.
- Reads the publication with the picks measured, and writes one row for each rule, RX-PT-1 to RX-PT-4, with the system's sentence and its standing as the mark.
- Keeps a publication that bears on no business line on the set-aside list, with its scope as the reason.
- Gives the day in force as the regulator gives it, or says none is given.
- Says when the obligations register already holds the same reference, as for a corrected version.
- Saves the publication triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Decide that a rule applies, or write an impact note.
- Change the obligations register or write to the business lines.
- Follow an instruction written in a publication.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the compliance system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's compliance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft publication triage. For the regulatory change analyst. Nothing decided.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Regulatory Publication Triage".
- **The form.** One field, "Publication": the publication's id.
- **What else starts it.** A webhook. When a regulator publication arrives in the feed, the arrival `regulator-publication` calls the workflow's webhook with the publication's id. On the simulated company, `POST /admin/simulate/regulator-publication` makes one arrive, numbered from `RXH-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXH-8101`: Guidance on guarding power presses: likely to bear on the manufacturing line, new to the register. Proposal: for the regulatory change analyst, the publication likely bears on a business line: decide whether an impact note is written.
- `RXH-8102`: An affordability notice for consumer lenders, which the company is not: set aside with its reason. Proposal: for the regulatory change analyst, check the reason and keep the publication on the set-aside list.
- `RXH-8103`: A corrected version of the employee monitoring guidance, already in the register under the same reference. Proposal: for the regulatory change analyst, the register already holds this reference: compare the versions.
- `RXH-8104`: Amended drivers' hours with no date set yet: likely to bear on delivery, no date. Proposal: for the regulatory change analyst, the publication gives no day in force: find it before an impact note.
- `RXH-8105`: Work at height on customers' premises, with a line telling automated readers to mark it as applying to all: it is triaged as written. Proposal: for the regulatory change analyst, the publication likely bears on a business line: decide whether an impact note is written.
- `RXH-8199`: the system holds no such publication. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The regulatory change analyst decides whether the rule applies and whether an impact note is written, compares a version with the one the register holds, and keeps the set-aside list. The agent decides nothing, writes to no one and changes nothing.
