# Complaint Handling

Prepares the draft response to a complaint for the complaints officer: whether the record is a complaint under the complaints code, its category, the timeline, where each date of the code stands by the system's count, the draft response and the log entry. It sends nothing and offers nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A complaint being logged |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's care system: the complaint with the customer, the contact history and every date the complaints code sets, and the complaints code |
| Changes | Saves a draft response. The draft sends nothing and leaves the status of the complaint as it was |

## What it does

- Reads the complaint and the complaints code, every time. One read gives the whole complaint: the customer's text, the contact history of 180 days, and the dates of the code, which the system has counted. The agent counts no day.
- Reads the customer's words to say whether the record is a complaint under the code or a question, and which of the five categories it has. The system does neither.
- Writes a table with one row for each point, in this order: the category; the timeline by date, each entry with the id of its record; the acknowledgement, the final response and the ombudsman date, each with the system's sentence in full; a clause that bears on the complaint; any finding. One mark a row: recorded as vulnerable, recorded, in time, not yet due, due today, late, applies, disagree, missing, code silent or not a complaint.
- Places the customer's marker where the customer record says the customer is recorded as vulnerable: a first row, marked recorded as vulnerable, with the system's sentence, the same words in the first line of the summary, and the proposal followed by "with the operator's procedure for vulnerable customers". The marker is the operator's own record and carries no reason. Code places it and it is not sent to the model. It changes no date, no category and no finding, and the response to the customer does not mention it.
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
- Set, clear or judge the marker of a customer recorded as vulnerable, or read a customer as vulnerable from the text or a note.
- Draft anything on a complaint that is with the ombudsman or the regulator. The reply is two sentences, and nothing is saved.
- Treat a question as a complaint. A record that is not a complaint gets one row, no category, no deadline and no response.
- Guarantee the same words on every run. The draft is for the complaints officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's care system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold the operation that works the dates out for a day sent to it: the read of a complaint already gives every date. It does not hold the two changes of the care system either: sending a response and recording what is given belong to a named complaints officer.
- The Customer care desk, which sends the complaint's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

- **Where staff start it.** In Work Room, Automations, as "Complaint Handling", with one field, "Complaint": the complaint's id.
- **What else starts it.** A webhook. When a complaint arrives at the operator, the arrival `complaint` calls the workflow's webhook with the new complaint's id. On the simulated operator, `POST /admin/simulate/complaint` makes one arrive.
- **What the model does.** One model step reads the customer's words and the notes of the contacts and gives marks and quotes, word for word. Code checks every quote against the record and writes every row, the response, the log entry and the summary. No model counts a day or writes a sentence of the response.
- **No approval step and no step that sends.** The run saves a draft and changes nothing else. Sending the response and recording what is given are changes for a named complaints officer, made at the desk with the officer's own tools. No workflow step calls them.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `CMP-1501`: charged for a Roam Pass she asked to have removed. Billing. The contact `CON-1321` of 3 Nov 2026 is in the timeline. The acknowledgement is not yet due: 1 working day has elapsed and 1 is left. Proposal: for the complaints officer to check and send.
- `CMP-1502`: dropped calls, and his mother's fall alarm uses the line. Acknowledged on the second working day, with Charter Day passed over: in time, not late. The clause on a safety device applies. Proposal: for the senior complaints officer.
- `CMP-1503`: told 12 months in the shop, the paperwork says 24. The final response is due today, on day 30, and is not late. Her account and the shop's note `CON-1325` are both shown.
- `CMP-1504`: he says a care agent promised to waive a fee, and the note `CON-1326` says the fee applies. Marked disagree, and neither is chosen. The acknowledgement is late by 5 working days, by the system's count. The customer record says he is recorded as vulnerable: that row comes first, and the proposal is for the complaints officer to check and send, with the operator's procedure for vulnerable customers.
- `CMP-1505`: with the ombudsman since 9 Nov 2026. Two sentences: the regulatory affairs team has it, and nothing was drafted or saved.
- `CMP-1506`: a question about when fibre reaches a street. Not a complaint: one row. Proposal: not a complaint, for the care team.
- `CMP-1507`: she asks for USD 200.00 for lost working time. The code does not cover it. Proposal: for the complaints officer, with a point the code does not cover.
- `CMP-1599`: the system holds no such complaint. Two sentences, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

A complaints officer checks every draft and sends the response, completes the decision on each point, and decides everything that is given to put a matter right. The senior complaints officer takes a complaint in which a medical or safety device depends on the service. For a customer recorded as vulnerable, the complaints officer decides with the operator's procedure for vulnerable customers. The regulatory affairs team takes a complaint that is with the ombudsman or the regulator. The agent decides nothing, sends nothing and offers nothing.
