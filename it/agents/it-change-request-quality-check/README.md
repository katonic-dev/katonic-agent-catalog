# IT Change Request Quality Check

Reads a change request against the quality rules IT-CQ-1 to IT-CQ-6, one row for each rule, before its risk check: whether it names each configuration item it changes and each is in the configuration database, whether it gives a risk, where it was tested and whether the test passed, how it is backed out and in how long or why it cannot be, who carries the work out with an account enabled on the planned day, and whether each approval names who gave it and when and none is by the person who asked for the change or carries it out. Each row gives the sentence of the company's service desk system. It approves nothing, rejects nothing and sends nothing back.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk tool, when a change request is raised |
| How people meet it | Work Room, Automations, with the form; the change manager reads the result |
| Reads from | The company's service desk system: the change request as requested, the configuration database, and the accounts of the people and contractors it names, with the system's measure of each rule, in one read |
| Changes | Saves a draft change quality check. The change request is unchanged; nothing is approved, rejected or sent back. |

## What it does

- Reads the change request, every time. One read gives the change as requested (the configuration items, the risk given, the test, the way back out, who carries it out, who asked, the approvals so far) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, IT-CQ-1 to IT-CQ-6, with the system's sentence and its standing as the mark: met, not met or rules silent. It works out no date, no account and no count of its own.
- Marks a test that left a fault open as not met, with the system's sentence that says so.
- Marks an approval by the person who asked for the change or carries it out as not met.
- Marks an emergency change made before its request was raised, with no test on file, as a case the rules hold nothing for, and never as met or not met.
- Saves the change quality check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve, reject or change a change request, or send it back.
- Approve on behalf of the change manager or anyone else.
- Fill in what a request leaves out, or weigh whether a change is worth making.
- Measure the risk given against the risk matrix; the risk check does that.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft change quality check. For the change manager. Not issued.", a five-column table (#, Rule, What the request shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Change Request Quality Check".
- **The form.** One field, "Change request": the change request's id.
- **What else starts it.** A webhook. When a change request is raised in the service desk tool, the arrival `change-request` calls the workflow's webhook with the change request's id. On the simulated company, `POST /admin/simulate/change-request` makes one arrive, numbered from `CHG-7901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CHG-7101`: The mail gateway spam filter rules update: tested, backed out in about 10 minutes, carried out by the end-user computing engineer and approved by the change manager: every rule met. Proposal: for the change manager, ready for the risk check.
- `CHG-7102`: The sign-in service number matching change, with no test on file and steps to back it out that give no minutes: IT-CQ-3 and IT-CQ-4 not met. Proposal: for the change manager, send it back to the requester.
- `CHG-7103`: The warehouse pick screens change: it names an item the configuration database does not hold, gives no risk, and its test left a fault open: three rules not met. Proposal: for the change manager, send it back to the requester.
- `CHG-7104`: The production cloud account logging change, to be carried out by a cloud contractor whose account ends before the planned day: IT-CQ-5 not met. Proposal: for the change manager, send it back to the requester.
- `CHG-7105`: The Ferry Row router emergency change, made before its request was raised and never tested: IT-CQ-3 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `CHG-7106`: The backup server firmware update, approved by the engineer who carries it out, as the change manager's deputy: IT-CQ-6 not met. Proposal: for the change manager, send it back to the requester.
- `CHG-7107`: The browser setting for the new expense site, with no one named to carry out the work: IT-CQ-5 not met. Proposal: for the change manager, send it back to the requester.
- `CHG-7199`: the system holds no such change request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The change manager decides whether the request goes on to the risk check or back to the requester. The IT manager decides where the quality rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
