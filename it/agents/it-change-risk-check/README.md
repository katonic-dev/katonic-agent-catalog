# IT Change Risk Check

Reads a change request against the change rules IT-CK-1 to IT-CK-5, one row for each rule, so that the change manager decides from a complete picture: whether the risk given to the change is at least what the risk matrix gives, whether the work falls inside a maintenance window of each service it works on and outside the change freezes, whether another change works on the same configuration item at the same time, and whether the approval the risk needs is on the change, each with the sentence of the company's service desk system. It approves nothing and schedules nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk tool, when a change request is raised |
| How people meet it | Work Room, Automations, with the form; the change manager reads the result |
| Reads from | The company's service desk system: the change request as requested, and the services, the maintenance windows, the change freezes and the other changes, with the system's measure of each rule, in one read |
| Changes | Saves a draft change risk check. The change request is unchanged; nothing is approved, scheduled or made. |

## What it does

- Reads the change request, every time. One read gives the change as requested (the configuration items, the planned start and end, whether the service stops, the way back out, the risk given, the approvals so far) and what the system worked out: the risk the matrix gives, and one standing and one sentence for each rule.
- Writes one row for each rule, IT-CK-1 to IT-CK-5, with the system's sentence and its standing as the mark: met, not met, missing or rules silent. It works out no time, no risk and no count of minutes.
- Marks work that ends exactly at the end of its window as keeping to it, with the system's sentence that says so.
- Marks a change in a change freeze, a change that runs past its window and a change that meets another change on the same configuration item as not met.
- Marks a change to a service with no maintenance window on file as a case the rules hold nothing for, and never as met or not met.
- Saves the change risk check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve, schedule, move or make a change.
- Approve on behalf of the change manager or the change board.
- Weigh whether a change is worth its risk, or suggest another time for it.
- Work out a risk, a time or a count of minutes of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft change risk check. For the change manager. Not issued.", a five-column table (#, Rule, What the change shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Change Risk Check".
- **The form.** One field, "Change request": the change request's id.
- **What else starts it.** A webhook. When a change request is raised in the service desk tool, the arrival `change-request` calls the workflow's webhook with the change request's id. On the simulated company, `POST /admin/simulate/change-request` makes one arrive, numbered from `CHG-7901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CHG-7001`: The core switch firmware update, high risk, approved by the change board, planned in the weekly infrastructure window and ending exactly at 06:00: every rule met. Proposal: for the change manager, every rule met.
- `CHG-7002`: The ERP database index rebuild, given low risk by its requester, on a tier 1 service with nothing stopped: IT-CK-1 not met, the matrix gives medium. Proposal: for the change manager, not ready while a rule is not met.
- `CHG-7003`: The ERP upgrade, approved by the change board and planned in the ERP window, which falls inside the finance close freeze: IT-CK-3 not met. Proposal: for the change manager, not ready while a rule is not met.
- `CHG-7004`: The remote access gateway certificate renewal, planned from 05:00 to 06:30 in a window that closes at 06:00: IT-CK-2 not met, 30 minutes after the window. Proposal: for the change manager, not ready while a rule is not met.
- `CHG-7005`: The file server storage expansion, planned while a backup agent update works on the same file server: IT-CK-4 not met. Proposal: for the change manager, not ready while a rule is not met.
- `CHG-7006`: The directory schema extension, which cannot be backed out and so is high risk, approved by the change manager only: IT-CK-5 missing. Proposal: for the change manager, an approval is missing.
- `CHG-7007`: The payroll and HR application patch, on a service with no maintenance window on file: IT-CK-2 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `CHG-7099`: the system holds no such change request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The change manager decides whether the change goes ahead, and the change board decides on a change of high risk. The IT manager decides where the change rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
