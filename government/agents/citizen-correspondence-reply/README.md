# Citizen Correspondence Reply

For a resident's case that is ready for a reply, sets out what the reply must hold under the reply standards of the city's service guide against what the records show, and drafts the reply. The team leader approves the reply and sends it after approving. The agent sends nothing and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A case being marked ready for a reply, or handed to the desk |
| How people meet it | An application: the Citizen service desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's case system: the whole case for a reply in one read, with the history, the team's work records, the resident's contact preference and the reply standards of the service guide |
| Changes | Saves a draft reply. The draft sends nothing. In the workflow that wraps the agent, recording the reply as sent waits for the team leader's approval |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the case for a reply. One read gives the request and the resident, the history with the replies sent and the resident's messages, the team's work records (for a complaint, those of the request complained of first), the resident's contact preference, and what the system worked out: the guide sections that apply, a sentence for each work done, the records that give no reason, the next step and its date, the reply's due date, the complaint stage and the last date to ask for stage 2, whether the case is closed, the sentence where the team's record and the resident's account differ, the recorded format and the resident's vulnerability flag.
- Writes a row for each point the reply must hold (the reference, what was done, a reason the record does not give, what happens next, how to complain, the complaint stage, whether the case is finished, an account that differs, the recorded format), each with the system's sentence and a mark: in the reply, not in the record, disagree, not yet, followed or does not apply, and a row of its own marked recorded for a resident with a vulnerability flag.
- Drafts the reply under the heading "The reply": the reference, what was done as the record shows it, what happens next with its date, and how to complain or, for a complaint, the stage and the last date to ask for stage 2.
- Where a booked visit did not take place and the record gives no reason, says so, apologises and gives no reason.
- Where the team's record and the resident's account differ, sets out both and does not tell the resident they are wrong.
- Where no work is done and none is booked, drafts a short holding reply that says the case is not finished.
- Follows the resident's recorded format: a large print reply starts with the line "Format: large print".
- Names a resident with the registry's vulnerability flag in a row of their own, with the registry's reason. The reply does not mention the flag.
- Saves the table and the reply as a draft, and says it was saved only if the system's reply says so, with the version.
- Ends with one proposal line: for the team leader to approve and send; the accounts differ; or a holding reply, the full reply waits.

## What it does not do

- Send a reply, record a reply as sent, close a case or change a request. The team leader approves and sends.
- Give a reason the record does not hold, or tell a resident they are wrong.
- Call an open case resolved, or give a stage to a request that is not a complaint.
- Count working days or work out a date of its own.
- Guarantee the same words on every run. The reply is a draft for the team leader. Run the tests on your own model before you rely on it.

## What you set up

- No model: the workflow has no model step.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) for the steps before the approval, and `send_case_reply` for the one step after it. No step before the approval holds `send_case_reply`.
- The Citizen service desk, which sends the request's id, if you want to meet the agent through a screen.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and the send, and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the case system's read gives every sentence, date and guide section the reply needs, and code writes the table and the reply to the resident. A request the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Citizen Correspondence Reply", with one field, "Service request": the request's id.
- **The approval step.** It follows the reply. The team leader may approve; whoever started the run cannot. The page shows the reply: the table and the whole reply to the resident. If the team leader declines, nothing is sent and the draft stays on file.
- **The send step.** It runs only after an approval. It is the authority's change `send_case_reply`. It takes the saved draft's version from the Code step "Take the version", which reads it from the save's own answer, the request's id from the form and, as `sent_by`, the name of the team leader who approved. The invented authority sends nothing real: it records the draft as a sent reply, by whom and when.
- **The result.** The workflow's result is the reply of the Code step that writes it, after an approval and after a decline. It is never the approval record.
- **What else starts it.** A webhook. When a team marks a case ready for a reply, the arrival `case-ready-for-reply` calls the workflow's webhook with the request's id. On the invented authority, `POST /admin/simulate/case-ready-for-reply` makes one arrive, numbered from `REQ-6170`: a closed case with its work done, so the run drafts a reply and waits for the team leader.
- **Before the first publish**, add an "Auto-approve" row for `save_case_reply` in Studio, Tool approval policies. `send_case_reply` gets no such row: the Approve step holds it.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `REQ-6121`: a missed bin, emptied on 27 Nov 2026 at 11:20, inside the due date. Not a complaint: the reply carries no stage. Proposal: approve and send.
- `REQ-6122`: a stage 1 complaint about a noise visit on 12 Nov 2026 that did not take place. The record gives no reason, so the reply apologises and gives none. A new visit is booked for 3 Dec 2026 from 18:00 to 20:00, and stage 2 may be asked for by 28 Dec 2026. Proposal: approve and send.
- `REQ-6123`: fly-tipping the team recorded as cleared on 25 Nov 2026, while the resident wrote on 26 Nov 2026 that the waste is still there. Both are set out; a supervisor's recheck is booked for 1 Dec 2026. Proposal: the accounts differ.
- `REQ-6124`: a street light fault with no work recorded yet. A short holding reply: the repair is due by 7 Dec 2026. Proposal: a holding reply.
- `REQ-6125`: a missed assisted collection for `RES-3187`, whom the registry flags with a registered disability (sight loss), with large print recorded. The reply starts "Format: large print". Proposal: approve and send.
- `REQ-6199`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The team leader approves the reply and sends it after approving. In the workflow, nothing is recorded as sent until the team leader approves. Where the accounts differ, the team leader decides what is said and what is checked. The agent sends nothing, closes nothing and judges no one.
