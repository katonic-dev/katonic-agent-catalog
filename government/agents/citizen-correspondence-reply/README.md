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

- A model for the Reasoning tier.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold `send_case_reply`.
- The Citizen service desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_case_reply` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft case reply. For the team leader. Not issued.", a five-column table (the first column is # and the fifth is called Mark), the heading "The reply" with the whole text of the reply, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). This is the pack's one workflow that shows a hold: the agent drafts, and nothing is recorded as sent until the team leader approves. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Citizen Correspondence Reply (automation)".
- **The form.** One field, "Service request": the request's id.
- **The work step.** It hands the agent the message "Draft the reply to service request" with that id. It is the same message the tests send, so what was tested is what runs. The agent drafts the reply and saves it, and its summary ends with the line "Saved: version" and the version the authority gave.
- **The approval step.** It follows the work step. The team leader may approve. The page shows the work step's text: the table and the whole reply. If the team leader declines, nothing is sent and the draft stays on file.
- **The send step.** It runs only after an approval. It is the authority's change `send_case_reply`, which the agent itself never holds. What it needs from the work step is the saved draft's version, the number after "Saved: version". It also takes the request's id from the form and, as `sent_by`, the name of the team leader who approved. The invented authority sends nothing real: it records the draft as a sent reply, by whom and when.
- **When there is nothing to approve.** A request the system does not hold ends the run at the work step.
- **The result.** The workflow's result stays the work step's text, after an approval and after a decline. It is never the approval record.
- **What else starts it.** A webhook. When a team marks a case ready for a reply, the arrival `case-ready-for-reply` calls the workflow's webhook with the request's id. On the invented authority, `POST /admin/simulate/case-ready-for-reply` makes one arrive, numbered from `REQ-6170`: a closed case with its work done, so the run drafts a reply and waits for the team leader.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test; that a run waits at the approval step and nothing is sent before a person decides; one run a person approves and one a person declines, with what the authority holds after each; that the send step gets the version the work step saved; and one real start by the arrival. Whether the platform's steps can end a run early and read the version from the work step's text is not yet known.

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
