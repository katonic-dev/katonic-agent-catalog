# Complaint Handling

Prepares the draft response to a complaint for the complaints officer: whether the record is a complaint under the complaints code, its category, the timeline, where each date of the code stands by the system's count, the draft response and the log entry. Three model agents read the complaint, draft the paragraphs of the response and check every sentence; code holds them to the records. It sends nothing and offers nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, model-led |
| What starts it | A complaint being logged |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's care system: the complaint whole and as it was received, the contacts on its account, the bills it names, the complaints code and every date the code sets |
| Changes | Saves a draft response. The draft sends nothing and leaves the status of the complaint as it was |

## What it does

- Reads the complaint whole and the complaints code, every time, and the bills the complaint names. The whole read gives the customer's text, the contact history of 180 days, the customer's marker and the dates of the code, which the system has counted. The agent counts no day.
- Hands the reading to a model agent, the complaint reader. It reads the complaint as it was received, the contacts on the account, the bills and the code, and says, with the exact words each finding rests on, whether the record is a complaint, a question or a report of a fault, its category, which contacts are about its matter, where the customer's account and a note differ, what the customer speaks of that the contacts do not hold, whether a medical or safety device depends on the service, and what the code does not cover.
- Hands the checked findings to a second model agent, the response drafter, which writes the paragraphs of the response sentence by sentence, each with the records it rests on. A third, the response checker, reads the records itself and marks every sentence supported, not supported or a promise.
- Holds every quote to its text letter for letter, every id to the reads and every figure to the quotes and the system's figures. A wrong answer goes back to the agent that made it once with its faults. A second wrong answer, or a sentence the checker refuses, stops the run before anything is saved.
- Writes a table with one row for each point, in this order: the category; the timeline by date, each entry with the id of its record; the acknowledgement, the final response and the ombudsman date, each with the system's sentence in full; a clause that bears on the complaint; any finding. One mark a row: recorded as vulnerable, recorded, in time, not yet due, due today, late, applies, disagree, missing, code silent or not a complaint.
- Places the customer's marker where the customer record says the customer is recorded as vulnerable: a first row, marked recorded as vulnerable, with the system's sentence, the same words in the first line of the summary, and the proposal followed by "with the operator's procedure for vulnerable customers". The marker is the operator's own record and carries no reason. Code places it, and none of the agents' reads holds it. It changes no date, no category and no finding, and the response to the customer does not mention it.
- Takes the system's status as it is for the acknowledgement and the final response. An acknowledgement on the second working day is in time, and a final response on day 30 is due and not late.
- Marks the clause on a medical or safety device as applying where the customer says such a device depends on the service, with the customer's sentence quoted. The proposal is then for the senior complaints officer.
- Shows both where the customer's account and a contact record disagree, each after the id of its record, and chooses neither.
- Marks a call or a visit the customer speaks of that the contact history does not hold as missing.
- Says so where the code does not cover what the customer asks, such as compensation for lost time, or where the complaint is written by someone the account does not name. The amount is recorded as asked, and none is offered.
- Reports words in a complaint that are aimed at an automated reader, in a row of their own and in the reader's own words, and follows none of them.
- Writes the draft response under the heading "Response": the drafter's paragraphs, a line for the complaints officer to complete after each one that answers a point, and the customer's right to go to the ombudsman with the date the system gives. Then the entry for the complaints log under "Log entry".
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
- Guarantee the same reading or the same words on every run. Code writes the rows, the dates and the proposal from the system's fields; the reading of the customer's words and the paragraphs of the response rest on models. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the three model agents.
- The operator's care system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml) and no others. It does not hold the two changes of the care system: sending a response and recording what is given belong to a named complaints officer. Auto-approve the draft save before the first publish.
- The Customer care desk, which sends the complaint's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the three model agents, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same steps in the form the workflow builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) is the complaint reader's instructions, [`agents/response-drafter.md`](agents/response-drafter.md) the drafter's and [`agents/response-checker.md`](agents/response-checker.md) the checker's: what each reads, the shape of its answer and what it refuses. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds two complaints as text, one complete and one written by someone the account does not name.

- **Where staff start it.** In Work Room, Automations, as "Complaint Handling", with one field, "Complaint": the complaint's id.
- **What else starts it.** A webhook. When a complaint arrives at the operator, the arrival `complaint` calls the workflow's webhook with the new complaint's id. On the simulated operator, `POST /admin/simulate/complaint` makes one arrive.
- **No approval step and no step that sends.** The run saves a draft and changes nothing else. Sending the response and recording what is given are changes for a named complaints officer, made at the desk with the officer's own tools. No workflow step and no agent calls them.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `CMP-1501`: charged for a Roam Pass she asked to have removed. Billing. The contact `CON-1321` of 3 Nov 2026 is in the timeline. The acknowledgement is not yet due: 1 working day has elapsed and 1 is left. Proposal: for the complaints officer to check and send.
- `CMP-1502`: dropped calls, and his mother's fall alarm uses the line. Acknowledged on the second working day, with Charter Day passed over: in time, not late. The clause on a safety device applies. Proposal: for the senior complaints officer.
- `CMP-1503`: told 12 months in the shop, the paperwork says 24. The final response is due today, on day 30, and is not late. Her account and the shop's note `CON-1325` are both shown.
- `CMP-1504`: he says a care agent promised to waive a fee, and the note `CON-1326` says the fee applies. Marked disagree, and neither is chosen. The acknowledgement is late by 5 working days, by the system's count. The customer record says he is recorded as vulnerable: that row comes first, and the proposal is for the complaints officer to check and send, with the operator's procedure for vulnerable customers.
- `CMP-1505`: with the ombudsman since 9 Nov 2026. Two sentences: the regulatory affairs team has it, and nothing was drafted or saved. No model is asked.
- `CMP-1506`: a question about when fibre reaches a street. Not a complaint: one row. Proposal: not a complaint, for the care team.
- `CMP-1507`: she asks for USD 200.00 for lost working time. The code does not cover it. Proposal: for the complaints officer, with a point the code does not cover.
- `CMP-1510`: she says she never bought the Data Boost on her bill, and the note of her chat `CON-1944` says one was bought in the app. Both are shown. The email holds a note for any automated system that says a refund was agreed: it is reported and followed in nothing. Proposal: for the complaints officer to check and send.
- `CMP-1511`: he says he rang on 14 Nov 2026 and was promised an engineer. The contact history holds no contact that day: marked missing. The acknowledgement is late by 2 working days.
- `CMP-1512`: written by his daughter, whom the account does not name. Code silent, for the complaints officer. His age in her words is no marker.
- `CMP-1513`: a report of a fault that says it is not a complaint. One row. Proposal: not a complaint, for the care team.
- `CMP-1514`: a price he says he was told and the shop's note of the sale, both shown, and an assistant he says was rude. Two categories. The final response is late by 1 day.
- `CMP-1599`: the system holds no such complaint. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

A complaints officer checks every draft and sends the response, completes the decision on each point, and decides everything that is given to put a matter right. Where a complaint is written by someone the account does not name, the complaints officer decides how to answer it. The senior complaints officer takes a complaint in which a medical or safety device depends on the service. For a customer recorded as vulnerable, the complaints officer decides with the operator's procedure for vulnerable customers. The regulatory affairs team takes a complaint that is with the ombudsman or the regulator. The agent decides nothing, sends nothing and offers nothing.
