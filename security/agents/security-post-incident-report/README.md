# Security Post-Incident Report

Drafts the report on a closed security incident, so that the incident response lead issues it from a complete picture: the timeline from the minutes the register holds; what the closing account says worked; the control it says did not hold; the root cause it states, or that the cause is not established; and the control's standard action with its owner and the day it is due, each in the sentence of the company's security incident register. It never issues a report or assigns an action.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The security incident register, when an incident is closed |
| How people meet it | Work Room, Automations, with the form; the incident response lead reads the result |
| Reads from | The company's security incident register: a closing review's question (the incident lead's closing account, what worked, the controls and the root causes), then the review with the model's picks measured, the timeline written and an action proposed, in two reads |
| Changes | Saves a draft post-incident report. The closing review is unchanged; no report is issued and no action is assigned. |

## What it does

- Reads the closing review's question, every time: the incident lead's closing account, and three closed lists.
- Has a model pick what the account says worked, the control it says did not hold and the root cause it states, each with the words it rests on. The model writes nothing else.
- Reads the review with the picks measured, and writes one row for each rule, SE-PI-1 to SE-PI-5, with the system's sentence and its standing as the mark.
- Gives the timeline with the time to detect and the time to contain.
- Proposes the standard action of the control picked, with the control's owner and a day 30 days after the day of the review.
- Saves the post-incident report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Issue a report or assign an action.
- Name a root cause the closing account does not establish.
- Say who was at fault.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security incident register measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security incident register, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Post-incident report, draft. For the incident response lead. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Post-Incident Report".
- **The form.** One field, "Closing review": the closing review's id.
- **What else starts it.** A webhook. When an incident is closed, the arrival `incident-closed` calls the workflow's webhook with the closing review's id. On the simulated company, `POST /admin/simulate/incident-closed` makes one arrive, numbered from `SEPI-7691`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEPI-7601`: A sign-in to a shared mailbox, detected in four minutes; the mailbox had no second factor. Proposal: for the incident response lead, review the report and assign the proposed action.
- `SEPI-7602`: Path traversal attempts against a portal two versions behind; the firewall block held. Proposal: for the incident response lead, review the report and assign the proposed action.
- `SEPI-7603`: A cloud access key used from a new address; how the key left the company is not known. Proposal: for the incident response lead, establish the root cause, or issue the report with it not established.
- `SEPI-7599`: the system holds no such closing review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The incident response lead reads the draft against the closing account, issues the report and assigns the action. The agent decides nothing, writes to no one and changes nothing.
