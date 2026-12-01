# Complaint Response Drafting

For a complaint, sets out the acknowledgement and the final response due, the timeline of every contact on its ticket, the records behind each point raised, the remedy asked against the complaints handler's limit, whether the handler is the person complained about, any subcontractor's staff it is about and the referral wording, each with the company support system's sentence, and drafts the final response. A handler who is the person complained about is named as a control point in a row of its own, as the record that holds it, accusing no one. The workflow then stops for the complaints handler, or the customer service lead where the remedy is above the handler's limit, who approves or declines; only on approval is the response recorded as sent, in the approver's name. It sends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with an approval |
| What starts it | A complaint ready for its final response, called by the service desk's own tool, or the complaint handed to the desk |
| How people meet it | A complaint: the Resolutions desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the complaint with its ticket, points, records, remedy and handler, the timeline, the final response due, the referral wording and the system's measure of each complaint rule, in one read |
| Changes | Saves a draft, with the final response. The draft sends nothing. The workflow records the response as sent only after the approver approves |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder, with one model step for the sentence on each point and the approver's Approve step before the response is recorded as sent. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the complaint, every time. One read gives the complaint as held and what the system worked out: a standing and a sentence for each check, the timeline, the final response due, the referral wording of KB-31 and the proposal the rules give.
- Writes one row for each check, in the order of CM-9, with the system's sentence and its standing as the mark: met, not met, listed, found, nothing found, within, above the limit, does not apply, control point, disagree or rules silent. It works out no date and no limit, and judges no row again.
- Gives a goodwill credit of exactly USD 250.00 as within the complaints handler's limit, with the system's sentence; above it, names the customer service lead.
- Names a record a point names and the system does not hold as nothing found, and never describes it.
- Where the ticket's history and the acknowledgement message give a different acknowledgement date, gives the days each way and chooses neither.
- Where the complaint is about a subcontractor's staff, marks it rules silent.
- Names a handler who is the person complained about in a row of its own, marked control point, and names no person as to blame and no motive.
- Drafts the final response in a fixed frame: the complaint and the date received, one sentence for each point, the remedy as asked, the referral wording word for word and the sign-off. It says nothing on whether the complaint is upheld.
- Saves the draft with the response, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to approve; overdue, ready to approve; above the handler's limit, for the customer service lead; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Send a final response or record one as sent. The workflow records it after the approver approves.
- Approve a response, decide whether a complaint is upheld, or give a refund, a credit or a replacement.
- Write to a customer.
- Work out a date due, a count of days or a limit of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The response is a draft for the person who approves it. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save. `send_complaint_response` is the workflow's own step after the approver's Approve step, and the agent never holds it.
- A model for the Reasoning tier, for the chat form and for the workflow form's one model step.
- The Resolutions desk, which sends the complaint's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, a Code step checks the read and asks the model for one sentence on each point, a Code step holds those sentences to the records and writes the response round them, a Tool step saves the draft, Code steps write the reply and let only a response ready to approve go on, then an Approve step for the complaints handler (or the customer service lead) and the Tool step that records the response as sent. Its README holds the steps, the model's prompt, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_complaint_response` in Studio, Tool approval policies. Leave `send_complaint_response` held: it runs only after the Approve step.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft complaint response. For the complaints handler. Not sent.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, the heading "Final response" with the response as one paragraph, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Complaint Response Drafting".
- **The form.** One field, "Complaint": the complaint's id.
- **What a run does.** It takes the message "Draft the response to complaint" with that id. It is the same message the tests send, so what was tested is what runs. Where the saved draft is ready to approve, the run stops at an approval step for the complaints handler, or for the customer service lead where the remedy is above the handler's limit, who sees the table and the whole response. Only on approval does the next step record the response as sent, in the approver's name. On a decline nothing is recorded. The workflow's result is the reply, word for word, either way.
- **What else starts it.** A call from the service desk's own tool, when a complaint is ready for its final response. The invented company raises no arrival for that.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one approval and one decline by a person.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CMP-4701`: acknowledged after 1 day, the final response due 15 Dec 2026, three points each found, a goodwill credit of exactly USD 250.00, within the handler's limit. Proposal: ready to approve. After EMP-3382 approves, the workflow records the response as sent; a second send is refused.
- `CMP-4702`: acknowledged after 5 days, the final response due 26 Nov 2026, passed. Proposal: overdue, ready to approve.
- `CMP-4703`: JOB-7731 not held; a goodwill credit of USD 400.00, above the handler's limit. Proposal: for the customer service lead.
- `CMP-4704`: the handler is the person the complaint is about: a control point. Proposal: a control point first.
- `CMP-4705`: by the history acknowledged after 2 days, by the message after 4. Proposal: the records disagree.
- `CMP-4706`: about a driver of Fenwick Freight, a subcontractor. Proposal: the rules do not cover it.
- `CMP-4799`: the system holds no such complaint. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The complaints handler approves or declines the final response, and the customer service lead where the remedy is above the handler's limit; only then is it recorded as sent. The handler settles a disagreement between the history and the acknowledgement message; a complaint whose handler is the person complained about, and one about a subcontractor's staff, go to the customer service lead. The agent decides nothing, judges no one and sends nothing.
