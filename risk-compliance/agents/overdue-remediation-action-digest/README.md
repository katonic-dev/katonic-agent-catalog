# Overdue Remediation Action Digest

Reads a function's weekly digest of remediation actions and prepares the overdue action digest, so that the head of function decides on escalation from a complete picture: one row for each open action with its owner, its due date, the days past due, a reminder drafted for the owner where it is past due, and whether it meets the escalation rule, each with the sentence of the company's control testing system. It sends nothing and escalates nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The control testing system, when the weekly digest of a function's actions is opened |
| How people meet it | Work Room, Automations, with the form; the issue manager reads the result |
| Reads from | The company's control testing system: the action digest as opened, the remediation actions of the function and the employee register, in one read |
| Changes | Saves a draft overdue action digest. The remediation actions are unchanged; no reminder is sent, nothing is escalated and no due date is moved. |

## What it does

- Reads the action digest, every time. One read gives the digest as opened (the function, the day) and what the system worked out: one standing and one sentence for each open action.
- Writes one row for each open action, with the system's sentence and its standing as the mark: meets escalation, past due or not yet due.
- Gives each action's owner, due date and days past due.
- Gives, where an action is past due, the reminder the system drafted for its owner, marked as not sent.
- Names the actions that meet the escalation rule, for the head of function.
- Drafts the reminder for the head of function where the owner is not in the employee register.
- Saves the overdue action digest as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a reminder or escalate an action.
- Move a due date or close an action.
- List a closed action.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the control testing system's fields and sentences.
- The company's control testing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft overdue action digest. For the issue manager. No reminder sent.", a five-column table (#, Action, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Overdue Remediation Action Digest".
- **The form.** One field, "Action digest": the action digest's id.
- **What else starts it.** A webhook. When the weekly digest of a function's remediation actions is opened, the arrival `action-digest` calls the workflow's webhook with the action digest's id. On the simulated company, `POST /admin/simulate/action-digest` makes one arrive, numbered from `RXOD-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXOD-6101`: Finance has one action 12 days late and one 45 days late: reminders drafted, the second for escalation. Proposal: for the head of function, decide on escalation of the actions that meet the escalation rule.
- `RXOD-6102`: IT's leaver action has been moved twice, and the backup restore test belongs to someone who has left. Proposal: for the head of function, decide on escalation of the actions that meet the escalation rule.
- `RXOD-6103`: Production has two late actions, one exactly 30 days late: reminders only, no escalation. Proposal: for the issue manager, check the reminder drafts and decide whether to send them.
- `RXOD-6104`: The second source for coil is 40 days late; the tender declaration is not due yet. Proposal: for the head of function, decide on escalation of the actions that meet the escalation rule.
- `RXOD-6105`: The warehouse has nothing late this week; the old licence tracker action is closed. Proposal: for the issue manager, no action of the function is past due: nothing to send.
- `RXOD-6199`: the system holds no such action digest. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The head of function decides on escalation, the issue manager decides whether each reminder is sent, and the action owners do the actions. The agent decides nothing, writes to no one and changes nothing.
