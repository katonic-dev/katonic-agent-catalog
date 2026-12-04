# Mover Access Change Pack

Reads one mover record, IT's record of HR's notice of a move to another department, and lists each group the move changes with a mark, so that the identity administrator acts from a complete picture: the groups of the old role profile and department to remove, the groups of the new ones to give, and any other group the mover holds, marked done, to do, overdue or rules silent, each with the sentence of the company's identity system and the day it is due. It adds and removes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The identity system, when HR's notice of a move to another department arrives |
| How people meet it | Work Room, Automations, with the form; the identity administrator reads the result |
| Reads from | The company's identity system: the mover record as received, and every group the move changes with the system's measure, in one read |
| Changes | Saves a draft mover pack. The mover record and the groups are unchanged; nothing is added or removed. |

## What it does

- Reads the mover record, every time. One read gives the record as received (the mover, the departments, the move date, the old and the new line manager, when the notice came) and what the system worked out: the facts, the day the old groups are to be removed by, and one standing and one sentence for each group.
- Writes one row for each group in the system's order (the groups to remove, the groups to give, then any other group the mover holds) with the system's sentence and its standing as the mark: done, to do, overdue or rules silent. It works out no date.
- Marks an old group still held after the fifth working day after the move date as overdue, and one still held on that day as to do.
- Marks a group given by an earlier access request as a case the rules hold nothing for.
- Saves the mover pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Add or remove a group, or change an account.
- Approve keeping an old group.
- Weigh whether the mover needs a group.
- Work out a date of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft mover pack. For the identity administrator. Not issued.", a five-column table (#, Group, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Mover Access Change Pack".
- **The form.** One field, "Mover record": the mover record's id.
- **What else starts it.** A webhook. When HR's notice of a move to another department arrives in the identity system, the arrival `mover-notice` calls the workflow's webhook with the mover record's id. On the simulated company, `POST /admin/simulate/mover-notice` makes one arrive, numbered from `MOV-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `MOV-6601`: A move from quality to production nine working days ago, with the quality groups still held: all three overdue. Proposal: for the identity administrator, remove the overdue groups first.
- `MOV-6602`: A move from customer service to sales exactly five working days ago, with the customer service group still held: to do, due on the day of the review. Proposal: for the identity administrator, the changes to make by their dates.
- `MOV-6603`: A move from plant engineering to quality, with the plant floor workstations kept through the new line manager's access request: every change made. Proposal: for the identity administrator, every change made.
- `MOV-6604`: A move from field maintenance to service planning, with the engineering drawings share held through an access request of the old line manager: rules silent. Proposal: for the IT manager, the rules do not cover a group.
- `MOV-6605`: A move from customer service to sales on 7 Dec 2026: every change to do, with the day each is due. Proposal: for the identity administrator, the changes to make by their dates.
- `MOV-6699`: the system holds no such mover record. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity administrator makes the changes, and the new line manager decides whether to keep an old group through an access request. The IT manager decides where the mover rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
