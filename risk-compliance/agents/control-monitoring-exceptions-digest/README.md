# Control Monitoring Exceptions Digest

Reads a day's digest of the automated control checks and prepares the exceptions digest, so that the control owners decide which tickets are raised from a complete picture: one row for each check with its control, the control's owner, what the run of the day found, the last good result and, where the check failed or drifted, a ticket drafted for the owner, each with the sentence of the company's control testing system. It fixes nothing and raises no ticket.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The control testing system, when the automated checks of the day have run |
| How people meet it | Work Room, Automations, with the form; the compliance monitoring analyst reads the result |
| Reads from | The company's control testing system: the monitoring digest as opened, the runs of the automated checks, the control library and the issue tracker, in one read |
| Changes | Saves a draft monitoring exceptions digest. The checks, the systems and the issue tracker are unchanged; no ticket is raised and nothing is fixed. |

## What it does

- Reads the monitoring digest, every time. One read gives the digest as opened (the day, the checks) and what the system worked out: one standing and one sentence for each check.
- Writes one row for each check, in the digest's order, with the system's sentence and its standing as the mark: failed, drifted, not run or passed.
- Names each check's control, the control's owner and the system it reads.
- Gives what the run of the day found and the last good result.
- Gives, where a check failed or drifted, the ticket the system drafted for the owner, marked as not raised, and drafts none where an issue is already open.
- Keeps a check with no run on the day as not run, never passed.
- Saves the monitoring exceptions digest as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Fix anything in a system or change a setting.
- Raise or close a ticket.
- Say whether a control works.
- Call a check that did not run passed.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the control testing system's fields and sentences.
- The company's control testing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft monitoring exceptions digest. For the compliance monitoring analyst. No ticket raised.", a five-column table (#, Check, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Control Monitoring Exceptions Digest".
- **The form.** One field, "Monitoring digest": the monitoring digest's id.
- **What else starts it.** A webhook. When the automated control checks of the day have run, the arrival `monitoring-digest` calls the workflow's webhook with the monitoring digest's id. On the simulated company, `POST /admin/simulate/monitoring-digest` makes one arrive, numbered from `RXD-4901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXD-4101`: The access review check found three accounts with no review in the quarter: failed, with a ticket drafted for the IT manager. Proposal: for the control owners, check the failed checks and the ticket drafts, and decide whether to raise them.
- `RXD-4102`: Two accounts hold admin rights the baseline does not list: drifted, with a ticket drafted. Proposal: for the control owners, check the drift against the baseline and decide whether to raise a ticket.
- `RXD-4103`: The call-back check has failed for three days and an issue is already open for it: no second ticket. Proposal: for the control owners, check the failed checks and the ticket drafts, and decide whether to raise them.
- `RXD-4104`: The backup check gave no result for the day: not run, never passed. Proposal: for the compliance monitoring analyst, a check did not run: find out why before relying on it.
- `RXD-4105`: A clean day, with the payroll check back to a pass after a failure on the day before. Proposal: for the compliance monitoring analyst, every check passed: nothing to raise.
- `RXD-4199`: the system holds no such monitoring digest. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The control owners decide which tickets are raised and how each exception is put right, and the compliance monitoring analyst finds out why a check did not run. The agent decides nothing, writes to no one and changes nothing.
