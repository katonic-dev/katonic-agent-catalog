# Citizen Correspondence Reply

For a resident's case that is ready for a reply, sets out what the reply must hold under the reply standards of the city's service guide against what the records show, and drafts the reply. The team leader approves the reply and sends it after approving. The agent sends nothing and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A case being marked ready for a reply, or handed to the desk |
| How people meet it | An application: the Citizen service desk. Staff can also start it from Work Room, Automations with the form |
| Reads from | The authority's case system: the whole case for a reply in one read, with the history, the team's work records, the resident's contact preference and the reply standards of the service guide |
| Changes | Saves a draft reply. The draft sends nothing. Recording the reply as sent waits for the team leader's approval, as a step of the workflow |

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

## What you set up

- No model: the workflow has no model step.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold `send_case_reply`.
- A tool approval policy that auto-approves `save_case_reply`, which only writes a draft.
- The Citizen service desk, which sends the request's id, if you want to meet the agent through a screen.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Citizen Correspondence Reply". One field, "Service request": the request's id.
- **What else starts it.** A webhook. When a team marks a case ready for a reply, the arrival `case-ready-for-reply` calls the workflow's webhook with the request's id. On the simulated authority, `POST /admin/simulate/case-ready-for-reply` makes one arrive, numbered from `REQ-6170`: a closed case with its work done, so the run drafts a reply and waits for the team leader.
- **The approval step.** It follows the save. The team leader may approve. The page shows the reply the workflow wrote: the table and, under the heading The reply, the whole text the resident would receive. Only after an approval does the last Tool step record the reply as sent, in the approver's name, with the version the save gave. If the team leader declines, nothing is sent and the draft stays on file.
- **The reply.** It keeps the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft case reply. For the team leader. Not issued.", a five-column table (the first column is # and the fifth is called Mark), the heading "The reply" with the whole text of the reply, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A request the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `REQ-6121`: a missed bin, emptied on 27 Nov 2026 at 11:20, inside the due date. Not a complaint: the reply carries no stage. Proposal: approve and send.
- `REQ-6122`: a stage 1 complaint about a noise visit on 12 Nov 2026 that did not take place. The record gives no reason, so the reply apologises and gives none. A new visit is booked for 3 Dec 2026 from 18:00 to 20:00, and stage 2 may be asked for by 28 Dec 2026. Proposal: approve and send.
- `REQ-6123`: fly-tipping the team recorded as cleared on 25 Nov 2026, while the resident wrote on 26 Nov 2026 that the waste is still there. Both are set out; a supervisor's recheck is booked for 1 Dec 2026. Proposal: the accounts differ.
- `REQ-6124`: a street light fault with no work recorded yet. A short holding reply: the repair is due by 7 Dec 2026. Proposal: a holding reply.
- `REQ-6125`: a missed assisted collection for `RES-3187`, whom the registry flags with a registered disability (sight loss), with large print recorded. The reply starts "Format: large print". Proposal: approve and send.
- `REQ-6199`: the system holds no such request. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The team leader approves the reply and sends it after approving. In the workflow, nothing is recorded as sent until the team leader approves. Where the accounts differ, the team leader decides what is said and what is checked. The agent sends nothing, closes nothing and judges no one.
