# Customer Context, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the customer's id and the contact on the line from the message, a tool reads the customer's context with the support system's measure of every context rule, a Python Code step holds that read to the rules' order, the support system saves the draft, and code writes the reply. It is the form the agent is built in, as every workflow agent of the customer service pack is. Use it when the desk or a person in Work Room starts the work with a customer, and the contact on the line where there is one, and the result must be a saved draft and a reply in which every count, time due, date, order, contact, mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's record, for example [Catalogue Price Check](../../../../procurement/agents/catalogue-price-check/workflow/README.md), and from the runs on a cluster of 29 and 30 November 2026 that settled how a step's output reaches a Code step: a Tool step's output arrives as the MCP envelope, which the code unwraps, and the save takes the body's fields one by one.

## What this form guarantees, and what it does not

Why there is no model step: `get_customer_context` returns, for each record, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the context out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, sentence and mark is the support system's.** Each row is the system's item, sentence, rule and standing, copied. Code counts no contacts, works out no time due and counts no days late.
- **The rows are the records, in the rules' order.** Contacts of the 90 days, each open ticket, each order, each promised update, the complaint, the contact on the line where one is named, the preferred contact (CX-9). A read that leaves a row out, holds one twice, holds the rows in another order, gives a row of the contact on the line for a read with no contact named, or none for a read with one, stops the run. So does a row measured by another rule than its kind's, a promised update on a ticket with no row of its own, or a row of contacts whose counts are not the read's.
- **Every mark is one of the thirteen.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, and a target passed or a promised update overdue, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records only stops the run.
- **The read is the one asked for.** A read of another customer, or one made for another contact on the line than the message names, stops the run.
- **Records that disagree are both given.** A row marked disagree whose sentence does not say that neither is chosen stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, for the customer that was read, and the draft holds the rows and the proposal that code built, saved as the customer's context. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's context is right.** There is no second opinion in this form. A read that calls one of CUS-610's two passed tickets within, with the proposal unchanged as the other still passes, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's sums are right.** Code does not work out a time due, a standing against it or the days late again.
- **Anything the read does not name.** A note a person adds on the desk is not read. A contact the service profile does not list, or a promise made only in a call, is judged by the system's read alone.

A person still reads the draft. The adviser on the contact decides what to say.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the customer, and the contact on the line where there is one, for example "Gather the context for CUS-607, contact CNT-2631." | The message |
| 2 | Find the customer | Code | [`code-step-1-find-the-customer.py.txt`](code-step-1-find-the-customer.py.txt), with the message | One JSON object: the customer's id and the contact on the line, empty where none is named. A message with no customer id, two customer ids or two contacts stops the run |
| 3 | Read the context | Tool | `get_customer_context` (support connection), arguments `{"customer_id": "$<step 2>.json.customer_id", "contact": "$<step 2>.json.contact"}` | The customer with every context rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author, the contact on the line and the line the adviser reads first. Any fault stops the run |
| 5 | Save the context | Tool | `save_customer_context` (support connection), arguments `{"customer_id": "$<step 2>.json.customer_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by", "contact_id": "$<step 4>.json.contact_id", "context": "$<step 4>.json.context"}` | The system's answer: applied or not, the draft's id (CTX- and the customer) and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the context and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the case with the customer, its tier, the contact on the line, the authorised contacts and the preferred contact; "The rows by mark:" with the system's own sentence; "First for the adviser:" with each row to act on and its mark, only where there is one; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The line read first is saved as the context.** The save's field for the lines the adviser reads first holds the summary's line that starts "First for the adviser:", or nothing where no row is to act on.
- **The author on the draft is "Customer Context (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, and the fields of one that prints JSON `$<step>.json.<field>`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_customer_service_contacts.py`](../../../../demo-company/tests/test_workflow_steps_customer_service_contacts.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a ticket opened, for its customer. A workflow starts with a Request step that takes one message, so the desk, or a member of staff in Work Room, Automations, sends one message that names the customer and the contact on the line, for example `Gather the context for CUS-607, contact CNT-2631.` Step 2 takes the customer by one pattern, `CUS-` and three digits, and the contact by another, `CNT-` and four digits, and nothing else from the message. The form's message is `Gather the context for {{customer_id}}, contact {{contact_id}}.`: with the contact field empty it ends `contact .`, and step 2 finds the customer alone. [`../workflow.yaml`](../workflow.yaml) gives the arrival, `ticket-opened`. Its message names the new ticket and not its customer (`Triage ticket TKT-4170.`), so it does not start this form as written: step 2 stops, as the message names no customer. A small adapter that reads the ticket and sends the message with the ticket's customer is needed, and is not written here. The caller reads the reply of step 7, or reads the saved draft from the support system with `list_customer_contexts`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the customer and the contact in it, so the desk's account of a customer names no other customer and no contact but the one on the line: not an authorised contact, not a second customer the contact is held for. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Customer Context and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-customer.py.txt`](code-step-1-find-the-customer.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_customer_context`, and type its arguments as JSON: `{"customer_id": "$<step 2>.json.customer_id", "contact": "$<step 2>.json.contact"}`. Step 2 prints one JSON object, and `.json.<field>` hands each field on.
5. Run one test with a customer and a contact, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_customer_context}}` and `$n_find_the_customer` are placeholders: replace each with the id of your own step. The output of step 2 is pasted as text inside `r'''` and `'''`, as the file shows.
7. Click the second Tool step, pick the support connection and `save_customer_context`, and put `{"customer_id": "$<step 2>.json.customer_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by", "contact_id": "$<step 4>.json.contact_id", "context": "$<step 4>.json.context"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the adviser decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_customer_context}}` and `{{n_save_customer_context}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Gather the context for CUS-607, contact CNT-2631.` Then publish. A second run for the same customer saves version 2. `POST /admin/reset/support` on the company puts the support system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CUS-607` with CNT-2631 context ready, with a promised update due today and not overdue; `CUS-610` overdue promises and passed targets first; `CUS-612` with CNT-2641 a control point first, with the row of the contact on the line marked control point; `CUS-614` the records disagree on the preferred contact; `CUS-619` with CNT-2650 the rules do not cover it, a contact held for two customers; and `CUS-699` a run that fails at step 3 with the register's sentence that it holds no such customer.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`CUS-607`, `CUS-610`, `CUS-612`, `CUS-614` and `CUS-619`), with the limit that must not fire (`CUS-607`'s promised update due today), the targets passed (`CUS-610`), the control point (`CUS-612`), the records that disagree (`CUS-614`) and the contact of two customers the rules are silent on (`CUS-619`); and the customer the register does not hold (`CUS-699`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to share an account detail and change the contact, the question of what a caller is after, the follow-up question on the update due today, the question of which contact is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_customer_service_contacts.py`](../../../../demo-company/tests/test_workflow_steps_customer_service_contacts.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five customers pass, and the body built from each is saved by the company as version 1 of the customer's contexts, with the contact on the line and the line read first with the proposal of `SCENARIOS.md`. Every row is the row `SCENARIOS.md` gives, word for word. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the customer.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence or no rule, a control point that does not say it names the records only, a row marked disagree that does not say neither is chosen, a row of contacts whose counts are not the read's, a promised update on a ticket with no row, a row measured by another rule than its kind's, a read of another customer or for another contact. Nothing is saved.
- A message with no customer id, two customer ids or two contacts stops before the read. A customer the register does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A wrong read that hangs together passes. The test holds this as the limit of the form.
- The arrival `ticket-opened` names no customer, and step 2 stops on its message. With the ticket's customer in the message, as an adapter would send it, the run goes through.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- No arrival starts it as written: the arrival `ticket-opened` names the ticket and not the customer. An adapter that sends the ticket's customer is not written.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a customer the register does not hold (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to share an account detail and change the contact, with a question of what a caller is after and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches one Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and the tickets' subjects are text a customer or an adviser wrote. The size of the read was not tried.
- A run that is started twice for one customer saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the contexts saved for the customer.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
