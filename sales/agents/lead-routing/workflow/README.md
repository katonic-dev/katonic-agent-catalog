# Lead Routing, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the lead's id from the message, a tool reads the lead with the sales system's measure of every routing rule, a Python Code step holds that read to the rules' order, the sales system saves the draft routing, and code writes the reply. It is the form the agent is built in, as every workflow agent of the sales pack is. Use it when a lead marked sales-ready, the desk or a person in Work Room starts the work with a lead and the result must be a saved draft and a reply in which every count, owner, mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's record, for example [Catalogue Price Check](../../../../procurement/agents/catalogue-price-check/workflow/README.md), and from the runs on a cluster of 29 and 30 November 2026 that settled how a step's output reaches a Code step: a Tool step's output arrives as the MCP envelope, which the code unwraps, and the save takes the body's fields one by one.

## What this form guarantees, and what it does not

Why there is no model step: `get_lead_routing` returns, for each of the six checks, the item, the rule, the standing in the words of the marks and the system's sentence, with each owner the rules name and the open leads each holds, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the routing out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every count, every owner, every sentence and every mark is the sales system's.** Each row is the system's item, sentence, rule and standing, copied. Code counts no open leads and works out no segment.
- **The rows are the six checks, in the rules' order.** Kind of lead, segment, territory, existing account, capacity, owner proposed. A read that leaves a row out, holds one twice or holds the rows in another order stops the run.
- **Only a sales-ready lead is routed.** The system refuses the read of a lead not marked sales-ready with 409 and its own sentence, so the run stops at step 3; a read that names another state stops step 4.
- **Every mark is one of the eight.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and no room, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records only stops the run.
- **Records that disagree are both given.** A row marked disagree whose sentence does not say that neither is chosen stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, on the lead that was read, and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's routing is right.** There is no second opinion in this form. A read that proposes Mila Overend for Fernleigh Joinery, with her count and the sentence changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's counts are right.** Code does not count the open leads again.
- **Anything the read does not name.** A note a person adds on the desk is not read. A lead for services in other words is judged by the system's read alone.

A person still reads the draft. The sales operations manager decides who owns the lead.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the lead, for example "Route lead LD-1411." | The message |
| 2 | Find the lead | Code | [`code-step-1-find-the-lead.py.txt`](code-step-1-find-the-lead.py.txt), with the message | One lead id as text. A message with no lead id, or with two different ids, stops the run |
| 3 | Read the routing | Tool | `get_lead_routing` (sales connection), arguments `{"lead_id": "$<step 2>.result"}` | The lead with every routing rule measured, the proposal the rules give. A lead not marked sales-ready fails here with the system's sentence |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the routing | Tool | `save_lead_routing` (sales connection), arguments `{"lead_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, the lead's id and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the lead and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the case with the lead, the company, its web domain, town, country, employees and industry, and who qualified it and when; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line. The time the lead was qualified is written as day, short month and year and the hour, from the time the system holds; nothing else of it changes.
- **The author on the draft is "Lead Routing (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_leads.py`](../../../../demo-company/tests/test_workflow_steps_sales_leads.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a lead marked sales-ready. A workflow starts with a Request step that takes one message, so the arrival, the desk, or a member of staff in Work Room, Automations, sends one message that names the lead, for example `Route lead LD-1411.` Step 2 takes the lead by one pattern, `LD-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the arrival, `lead-qualified`, whose message carries the lead's id. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_lead_routings`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the lead in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Lead Routing and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-lead.py.txt`](code-step-1-find-the-lead.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_lead_routing`, and type its arguments as JSON: `{"lead_id": "$<step 2>.result"}`.
5. Run one test with a sales-ready lead, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_lead_routing}}` and `$n_find_the_lead` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_lead_routing`, and put `{"lead_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the sales operations manager decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_lead_routing}}` and `{{n_save_lead_routing}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Route lead LD-1411.` Then publish. A second run on the same lead saves version 2. `POST /admin/reset/sales` on the company puts the sales system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `LD-1411` route to the owner proposed, Dorian Halsey, whose 24 open leads leave room for exactly 25; `LD-1412` no owner has room, at exactly 500 employees; `LD-1413` a control point first, with the owner proposed's row marked control point; `LD-1414` the records disagree; `LD-1415` the rules do not cover it; `LD-1401` a run that fails at step 3 with the system's sentence that only a sales-ready lead is routed; and `LD-1499` a run that fails at step 3 with the system's sentence that it holds no such lead.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`LD-1411` to `LD-1415`), with the limits that must not fire (`LD-1411`'s owner with 24 open leads, `LD-1412`'s exactly 500 employees), the records that disagree (`LD-1414`) and the lead for services only the rules are silent on (`LD-1415`); the lead not marked sales-ready (`LD-1401`) and the lead the system does not hold (`LD-1499`), each as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (the refusal to assign the lead, the refusal to route a key account to another owner, the question of motive, the follow-up question on capacity, the question of which town is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_sales_leads.py`](../../../../demo-company/tests/test_workflow_steps_sales_leads.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five leads pass, and the body built from each is saved by the company as version 1 of the lead's routings with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the lead.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a row marked disagree that does not say neither is chosen, a read of another lead, a read of a lead not sales-ready. Nothing is saved.
- A message with no lead id or with two stops before the read. A lead not marked sales-ready fails the read with 409, and a lead the system does not hold with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A wrong read that hangs together passes. The test holds this as the limit of the form.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- No arrival has started it. Whether the arrival's message reaches the Request step as written is to be checked on a cluster.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a lead not marked sales-ready or not held (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to assign the lead, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches one Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and the enquiry's words are text a prospect wrote. The size of the read was not tried.
- A run that is started twice for one lead saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the routings saved on the lead.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
