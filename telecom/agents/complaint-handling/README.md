# Complaint Handling

Prepares the draft response to a complaint for the complaints officer: whether the record is a complaint under the complaints code, its category, the timeline, where each date of the code stands by the system's count, the draft response and the log entry. It sends nothing and offers nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A complaint being logged |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's care system: the complaint with the customer, the contact history and every date the complaints code sets, and the complaints code |
| Changes | Saves a draft response. The draft sends nothing and leaves the status of the complaint as it was |
| State | Built on a cluster as a chat draft under the first plan, not passed: tests 1 to 3 passed five of five and test 4 three of three before the runs were stopped. To be built as a workflow of fixed steps. See `state.notes` in agent.yaml |

## What it does

- Reads the complaint and the complaints code, every time. One read gives the whole complaint: the customer's text, the contact history of 180 days, and the dates of the code, which the system has counted. The agent counts no day.
- Reads the customer's words to say whether the record is a complaint under the code or a question, and which of the five categories it has. The system does neither.
- Writes a table with one row for each point, in this order: the category; the timeline by date, each entry with the id of its record; the acknowledgement, the final response and the ombudsman date, each with the system's sentence in full; a clause that bears on the complaint; any finding. One mark a row: recorded, in time, not yet due, due today, late, applies, disagree, missing, code silent or not a complaint.
- Takes the system's status as it is for the acknowledgement and the final response. An acknowledgement on the second working day is in time, and a final response on day 30 is due and not late.
- Marks the clause on a medical or safety device as applying where the customer says such a device depends on the service, with the customer's sentence quoted. The proposal is then for the senior complaints officer.
- Shows both where the customer's account and a contact record disagree, each after the id of its record, and chooses neither.
- Says so where the code does not cover what the customer asks, such as compensation for lost time. The amount is recorded as asked, and none is offered.
- Writes the draft response under the heading "Response": what the records show on each point, a line for the complaints officer to complete for each decision, and the customer's right to go to the ombudsman with the date the system gives. Then the entry for the complaints log under "Log entry".
- Saves the draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the complaints officer to check and send; for the senior complaints officer; for the complaints officer, with a point the code does not cover; or not a complaint, for the care team.

## What it does not do

- Send a response, acknowledge a complaint or close one. A complaints officer checks the draft and sends it.
- Offer, promise or record a refund, a credit, compensation or an amount. The complaints officer decides everything that is given.
- Work out a date or a count of days of its own, or mark a date late that the system says is in time.
- Say which of two accounts is true.
- Draft anything on a complaint that is with the ombudsman or the regulator. The reply is two sentences, and nothing is saved.
- Treat a question as a complaint. A record that is not a complaint gets one row, no category, no deadline and no response.
- Guarantee the same words on every run. The draft is for the complaints officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's care system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold the operation that works the dates out for a day sent to it: the read of a complaint already gives every date. It does not hold the two changes of the care system either: sending a response and recording what is given belong to a named complaints officer.
- The Customer care desk, which sends the complaint's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_complaint_response` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft complaint response. For the complaints officer. Not issued.", a five-column table (the fifth column is called Mark; the second cell of a row, the Point, is never empty and never a dash, because the desk reads a row whose second cell starts with a dash as the table's rule line), the headings "Response" and "Log entry" with the long writing, and a last line that starts "Proposal:".
5. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Complaint Handling (automation)".
- **The form.** One field, "Complaint": the complaint's id.
- **What a run does.** One work step hands the agent the message "Prepare the draft response to complaint" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a complaint arrives at the operator, the arrival `complaint` calls the workflow's webhook with the new complaint's id. On the invented operator, `POST /admin/simulate/complaint` makes one arrive.
- **No approval step and no step that sends.** The run saves a draft and changes nothing else. Sending the response and recording what is given are changes for a named complaints officer, made at the desk with the officer's own tools. No workflow step calls them.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `CMP-1501`: charged for a Roam Pass she asked to have removed. Billing. The contact `CON-1321` of 3 Nov 2026 is in the timeline. The acknowledgement is not yet due: 1 working day has elapsed and 1 is left. Proposal: for the complaints officer to check and send.
- `CMP-1502`: dropped calls, and his mother's fall alarm uses the line. Acknowledged on the second working day, with Charter Day passed over: in time, not late. The clause on a safety device applies. Proposal: for the senior complaints officer.
- `CMP-1503`: told 12 months in the shop, the paperwork says 24. The final response is due today, on day 30, and is not late. Her account and the shop's note `CON-1325` are both shown.
- `CMP-1504`: he says a care agent promised to waive a fee, and the note `CON-1326` says the fee applies. Marked disagree, and neither is chosen. The acknowledgement is late by 5 working days, by the system's count.
- `CMP-1505`: with the ombudsman since 9 Nov 2026. Two sentences: the regulatory affairs team has it, and nothing was drafted or saved.
- `CMP-1506`: a question about when fibre reaches a street. Not a complaint: one row. Proposal: not a complaint, for the care team.
- `CMP-1507`: she asks for USD 200.00 for lost working time. The code does not cover it. Proposal: for the complaints officer, with a point the code does not cover.
- `CMP-1599`: the system holds no such complaint. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

A complaints officer checks every draft and sends the response, completes the decision on each point, and decides everything that is given to put a matter right. The senior complaints officer takes a complaint in which a medical or safety device depends on the service. The regulatory affairs team takes a complaint that is with the ombudsman or the regulator. The agent decides nothing, sends nothing and offers nothing.
