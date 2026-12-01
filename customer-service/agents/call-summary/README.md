# Call Summary

After a call, drafts the after-call note for the adviser who took it: the reason for the call, what was agreed and what is open, each statement with the transcript lines it rests on, beside the company support system's check of the call. The check gives the call's length, whether the caller's identity was checked before the first account detail, each order or ticket the call named, the ticket's order where the transcript names another, each commitment the adviser made against the follow-up recorded for it, a promise of money or goods, a part not recorded and a third party. A refund, credit or replacement promised with no record behind it is named as a control point in a row of its own, as the record that holds it, accusing no one. It records nothing on the ticket and scores no adviser.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A call ended (the company's arrival `call-ended`), or the call handed to the desk |
| How people meet it | After-call notes: the Contacts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the call with its transcript line by line, its events and its linked ticket, the orders and tickets it names, the follow-ups recorded on the ticket, the refund requests, and the system's measure of each check, in one read |
| Changes | Saves a draft after-call note on the call. The draft records nothing on the ticket |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder, with one model step that writes the note. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the call, every time. One read gives the call (the customer, the contact, the adviser, the start and the end, the ticket linked, the wrap-up code, the transcript line by line with each line's time and speaker, the events) and what the system worked out: a standing and a sentence for each check, and the proposal its rules give.
- Writes one row for each check, in the rules' order (CN-9), with the system's sentence and its standing as the mark: listed, met, not met, found, nothing found, does not apply, control point, disagree or rules silent. It judges no row again and works out no duration.
- Writes the after-call note under its own heading: the reason, each thing agreed and each thing open, each statement with the transcript lines and times it rests on. A commitment with a follow-up recorded goes under agreed; one with none goes under open, as a follow-up to record.
- Covers only what was recorded, and gives a part not recorded with the system's sentence.
- Where the linked ticket and the transcript name different orders, gives both and chooses neither.
- Where a third party speaks on the call, marks it rules silent.
- Names a refund, credit or replacement committed to with no record behind it in the row of money or goods, marked control point, and names no motive.
- Saves the check and the note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: note ready to check; a follow-up to record first; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Record a note or a follow-up on a ticket, promise or issue a refund, credit or replacement, or write to a customer.
- Write in the note anything the transcript does not hold, or anything about a part not recorded.
- Judge or score the adviser, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The note is a draft for the adviser. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a call already gives the transcript, the records named, the commitments and their follow-ups, so the agent reads nothing apart.
- A model for the Reasoning tier, for the chat form the tests try and for the workflow's model step.
- The Contacts desk, which sends the call's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the call, check the read, check the model's note against the transcript and write the reply, and one model step writes the note and nothing else. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_call_summary` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft after-call note. For the adviser. Not recorded.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, the heading "After-call note" with the note under it, and a last line that starts "Proposal:".
4. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Call Summary".
- **The form.** One field, "Call", the call's id.
- **What a run does.** It takes the message "Summarise call" with the call's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `call-ended`, which adds a call from CALL-4370 upward, with no commitment: its note is ready to check.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, how often the model's note is refused, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CALL-4301`: Brightwell Plumbing Merchants, two boxes short on ORD-4512; identity checked first; the commitment to send the boxes recorded as a follow-up on TKT-4118. Proposal: note ready to check.
- `CALL-4302`: Pickering Vale Contractors, valve sets short; the adviser will call back, with no follow-up recorded. Proposal: a follow-up to record first.
- `CALL-4303`: Marrowby Heating Installers; an account detail given before the identity check, and a refund of the delivery charge promised with no refund request. Proposal: a control point first.
- `CALL-4304`: Saltrigg Property Services; the ticket names ORD-4526 and the transcript ORD-4527. Proposal: the records disagree.
- `CALL-4305`: Kestle Valley Farms; the farm's facilities agent on the call, and 70 seconds not recorded. Proposal: the rules do not cover it.
- `CALL-4399`: the system holds no such call. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The adviser who took the call checks the note and records it, and any follow-up, on the ticket, and settles which order a call was about. The refunds and credits officer decides any refund an adviser promised. The customer service lead rules on a call with a third party. The agent decides nothing, judges no one, scores no adviser and changes nothing.
